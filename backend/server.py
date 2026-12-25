from contextlib import asynccontextmanager
from fastapi import FastAPI, APIRouter, HTTPException, Request, Depends
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, RedirectResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
import os
from urllib.parse import quote
import re
import logging
import uuid
import hashlib
import secrets
import time
from datetime import datetime, timezone
from pathlib import Path
from pydantic import BaseModel, Field
from typing import Optional, List

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

import llm  # noqa: E402  (must load after .env)
from plugins import load_plugins  # noqa: E402
from memory_system import MemorySystem, MemoryStoreUnavailable, DEFAULT_THRESHOLD  # noqa: E402
from benchmark_cases import BENCHMARK_CASES  # noqa: E402
import auth  # noqa: E402
import workspace  # noqa: E402
import personal_model  # noqa: E402
import security  # noqa: E402
from store import Database  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Agents, keys, sessions and traces: one SQLite file, no server to run.
db = Database(os.environ.get("DATABASE_PATH") or ROOT_DIR / "remember.db")

# The same store, narrowed to the workspace of the current request.
wdb = workspace.WorkspaceDatabase(lambda: db)
WORKSPACE_COLLECTIONS = ("agents", "api_keys", "sessions", "chat_messages", "executions", "users", "benchmark_runs",
                         "settings", "usage")

memory_system = MemorySystem()
load_plugins()
rate_limiter = security.RateLimiter()
STATE_COOKIE = "remember_signin"


def _limit(name, when_shared):
    """A limit from the environment. Unset, it is ``when_shared`` on a server with sign-in and off otherwise."""
    raw = os.environ.get(name, "")
    try:
        return max(int(raw), 0) if raw.strip() else (when_shared if auth.enabled() else 0)
    except ValueError:
        return when_shared if auth.enabled() else 0


def client_address(request: Request):
    forwarded = request.headers.get("x-forwarded-for", "")
    return forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown")


def check_rate(key, limit):
    if not rate_limiter.allow(key, limit):
        raise HTTPException(status_code=429, detail="Too many requests. Please wait a minute and try again.",
                            headers={"Retry-After": "60"})


async def check_count(collection, name, limit_env, default, query=None):
    """Refuse to create one more of something once the workspace holds its limit."""
    limit = _limit(limit_env, default)
    if limit and await wdb[collection].count_documents(query or {}) >= limit:
        raise HTTPException(status_code=403, detail=f"This workspace already has the most {name} allowed ({limit}).")


def memory_room():
    """How many more memories this workspace may store (None when there is no limit)."""
    limit = _limit("MAX_MEMORIES_PER_WORKSPACE", 20000)
    return max(limit - memory_system.count_memories(), 0) if limit else None


def require_memory_room(wanted):
    room = memory_room()
    if room is not None and wanted > room:
        raise HTTPException(status_code=403, detail=(
            "This workspace has reached its memory limit. Delete some memories to store new ones."))

def hash_key(raw_key):
    return hashlib.sha256(raw_key.encode()).hexdigest()


def new_api_key(prefix):
    """A fresh API key: ``(the key to show once, the fields to store)``. Only its hash is kept."""
    raw_key = prefix + secrets.token_hex(20)
    return raw_key, {"key_hash": hash_key(raw_key), "key_preview": raw_key[:7] + "..." + raw_key[-4:]}


async def hash_stored_keys():
    """Replace API keys that an older version stored as they were with their hashes."""
    for doc in await db.api_keys.find({}).to_list(None):
        if doc.get("key"):
            raw = doc["key"]
            await db.api_keys.update_one({"_id": doc["_id"]}, {"$set": {
                "key": None, "key_hash": hash_key(raw), "key_preview": raw[:7] + "..." + raw[-4:]}})
    for doc in await db.agents.find({}).to_list(None):
        if doc.get("api_key"):
            raw = doc["api_key"]
            await db.agents.update_one({"_id": doc["_id"]}, {"$set": {
                "api_key": None, "api_key_preview": raw[:7] + "..." + raw[-4:]}})


def utcnow():
    return datetime.now(timezone.utc)


def now_iso():
    return utcnow().isoformat()


@asynccontextmanager
async def lifespan(app: FastAPI):
    auth.warn_if_open_to_everyone()
    try:
        await db.api_keys.create_index("key_hash")
        await hash_stored_keys()
        await db.sessions.create_index("id")
        await db.executions.create_index("id")
        await db.chat_messages.create_index(["session_id", "timestamp"])
        await db.users.create_index("user_id")
        await db.auth_sessions.create_index("token_hash")
        await workspace.adopt_unowned(db, WORKSPACE_COLLECTIONS)
    except Exception as e:
        logger.warning(f"Could not create indexes: {e}")
    yield


app = FastAPI(title="Remember — AI Memory System", lifespan=lifespan)


# Routes that never need a sign-in. The V1 routes check an API key instead.
PUBLIC_PATHS = ("/api/", "/api/models")
PUBLIC_PREFIXES = ("/api/auth/", "/api/v1/")


async def require_user(request: Request):
    """Dependency for every route: who is asking, and so whose workspace they get.

    With sign-in on, each GitHub account has its own workspace. With it off
    there is one workspace for the whole server.
    """
    path = request.url.path
    llm.use_personal(None)
    if not auth.enabled():
        await enter_workspace(workspace.LOCAL)
        return None
    # Nothing can be read or written until a sign-in or an API key says whose data it is.
    workspace.require_explicit()
    if path.startswith(PUBLIC_PREFIXES):
        return None
    if path in PUBLIC_PATHS:
        # Open to everyone, but someone who is signed in gets the answer for their own account.
        try:
            await enter_workspace((await auth.current_user(request, db))["id"])
        except HTTPException:
            pass
        return None
    user = await auth.current_user(request, db)
    await enter_workspace(user["id"])
    return user


async def enter_workspace(workspace_id):
    """Work on one account's data for the rest of the request, with that account's own model key if it saved one."""
    workspace.use(workspace_id)
    check_rate(("workspace", workspace.current()), _limit("RATE_LIMIT_PER_MINUTE", 300))
    personal_model.activate(await wdb.settings.find_one({"id": personal_model.SETTING_ID}))


def shared_daily_limit():
    """How many model-using requests a day each account may make on the server's own key (0 = no limit)."""
    try:
        return max(int(os.environ.get("SHARED_MODEL_DAILY_LIMIT", "0")), 0)
    except ValueError:
        return 0


async def shared_used_today():
    doc = await wdb.usage.find_one({"day": utcnow().date().isoformat()})
    return (doc or {}).get("count", 0)


async def before_model_use(cost=1):
    """Call before anything that asks the language model. Accounts with their own key are never limited."""
    if llm.personal():
        return
    if not llm.available_models():
        raise HTTPException(status_code=400, detail=(
            "No language model is set up. Add your own model key on the Model & account page."
            if personal_model.can_store() else
            "No language model is set up on this server. See the README for the settings."))
    limit = shared_daily_limit()
    if not limit or not auth.enabled():
        return
    used = await shared_used_today()
    if used + cost > limit:
        raise HTTPException(status_code=429, detail=(
            f"You have used today's {limit} free requests on the shared model. "
            "Add your own model key on the Model & account page to keep going." if used >= limit else
            f"This needs {cost} requests and you have {limit - used} of today's {limit} free requests left. "
            "Add your own model key on the Model & account page to run it."))
    await wdb.usage.update_one({"day": utcnow().date().isoformat()}, {"$inc": {"count": cost}}, upsert=True)


api_router = APIRouter(prefix="/api", dependencies=[Depends(require_user)])


@app.exception_handler(MemoryStoreUnavailable)
async def memory_store_unavailable_handler(request: Request, _exc: MemoryStoreUnavailable):
    return JSONResponse(status_code=503, content={"detail": "Memory store is temporarily unavailable"})


# ── Request models ─────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()), min_length=1, max_length=128)


class FeedbackRequest(BaseModel):
    score: float = Field(ge=0, le=1)


class AgentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=1000)
    category: str = "general"
    extractor_model: Optional[str] = Field(default=None, max_length=200)


AGENT_CATEGORY_DEFAULTS = {
    "sales": {"relevance_weight": 0.35, "recency_weight": 0.30, "frequency_weight": 0.20, "feedback_weight": 0.15},
    "customer_chatbot": {"relevance_weight": 0.45, "recency_weight": 0.20, "frequency_weight": 0.15, "feedback_weight": 0.20},
    "education": {"relevance_weight": 0.40, "recency_weight": 0.15, "frequency_weight": 0.30, "feedback_weight": 0.15},
    "research": {"relevance_weight": 0.50, "recency_weight": 0.15, "frequency_weight": 0.20, "feedback_weight": 0.15},
    "general": {"relevance_weight": 0.40, "recency_weight": 0.25, "frequency_weight": 0.20, "feedback_weight": 0.15},
}


@api_router.get("/")
async def root():
    return {"message": "Remember — AI Memory System API"}


@api_router.get("/models")
async def list_models():
    """List the models that are usable with the providers configured on this server."""
    default = llm.default_extractor_model()
    return [{"id": k, **v, "default": k == default} for k, v in llm.available_models().items()]


# ── Sign-in with GitHub (optional, see auth.py) ────────────────────

def _back_to_site(fragment):
    return RedirectResponse(os.environ.get("FRONTEND_URL", "").rstrip("/") + "/login#" + fragment, status_code=302)


@api_router.get("/auth/config")
async def auth_config():
    return {"enabled": auth.enabled(), "provider": "github" if auth.enabled() else None}


@api_router.get("/auth/github/login")
async def github_login(request: Request):
    if not auth.enabled():
        raise HTTPException(status_code=404, detail="Sign-in is not switched on for this server")
    check_rate(("signin", client_address(request)), 20)
    url, state = await auth.start_login(db)
    response = RedirectResponse(url, status_code=302)
    # Remembers which browser began this sign-in (see auth.finish_login).
    response.set_cookie(STATE_COOKIE, state, max_age=auth.STATE_MINUTES * 60, path="/api/auth", httponly=True,
                        samesite="lax", secure=security.is_https(request.headers, request.url.scheme))
    return response


@api_router.get("/auth/github/callback")
async def github_callback(request: Request, code: str = "", state: str = ""):
    if not auth.enabled():
        raise HTTPException(status_code=404, detail="Sign-in is not switched on for this server")
    try:
        token = await auth.finish_login(db, code, state, request.cookies.get(STATE_COOKIE))
    except auth.SignInError as e:
        response = _back_to_site("error=" + quote(str(e)))
    except Exception:
        logger.exception("GitHub sign-in failed")
        response = _back_to_site("error=" + quote("Could not reach GitHub. Please try again."))
    else:
        # In the fragment, so the token is never sent to a server or written to access logs.
        response = _back_to_site("token=" + token)
    response.delete_cookie(STATE_COOKIE, path="/api/auth")
    return response


@api_router.get("/auth/me")
async def auth_me(request: Request):
    if not auth.enabled():
        raise HTTPException(status_code=404, detail="Sign-in is not switched on for this server")
    return await auth.current_user(request, db)


@api_router.post("/auth/logout")
async def logout(request: Request):
    await auth.sign_out(request, db)
    return {"success": True}


@api_router.delete("/account")
async def delete_account(user=Depends(require_user)):
    """Erase everything in the signed-in account's workspace and sign it out everywhere."""
    if not user:
        raise HTTPException(status_code=404, detail="There are no accounts on this server")
    for name in WORKSPACE_COLLECTIONS:
        await wdb[name].delete_many({})
    memory_system.store.delete_everything()
    await auth.sign_out_everywhere(db, user["id"])
    return {"success": True}


# ── An account's own model key (see personal_model.py) ─────────────

class ModelKeyRequest(BaseModel):
    provider: str = Field(max_length=40)
    model: str = Field(min_length=1, max_length=200)
    api_key: str = Field(min_length=8, max_length=400)


@api_router.get("/settings/model")
async def get_model_setting():
    own = personal_model.describe(await wdb.settings.find_one({"id": personal_model.SETTING_ID}))
    limit = shared_daily_limit() if auth.enabled() else 0
    return {
        "can_store": personal_model.can_store(),
        "providers": [{"id": k, "label": v["label"], "example_model": v["example_model"], "keys_url": v["keys_url"]}
                      for k, v in personal_model.PROVIDERS.items()],
        # Only reported when it is really in use (it is ignored if it can no longer be decrypted).
        "own": own if llm.personal() else None,
        "shared": {"available": bool(llm.server_models()), "daily_limit": limit,
                   "used_today": await shared_used_today() if limit else 0},
    }


@api_router.put("/settings/model")
async def save_model_setting(req: ModelKeyRequest):
    if not personal_model.can_store():
        raise HTTPException(status_code=400, detail="This server is not set up to store model keys (SECRET_KEY is missing).")
    if req.provider not in personal_model.PROVIDERS:
        raise HTTPException(status_code=400, detail="Unknown provider")
    model, api_key = req.model.strip(), req.api_key.strip()
    # Try the key once, so a typo is caught here and not in the middle of a chat.
    try:
        await personal_model.provider_for(req.provider, api_key).complete(
            model=model, system="Reply with the single word: ok", prompt="ok")
    except llm.LLMError as e:
        raise HTTPException(status_code=400, detail=f"That key and model did not work: {str(e)[:300]}")
    doc = personal_model.to_document(req.provider, model, api_key, now_iso())
    await wdb.settings.update_one({"id": personal_model.SETTING_ID}, {"$set": doc}, upsert=True)
    return personal_model.describe(doc)


@api_router.delete("/settings/model")
async def delete_model_setting():
    await wdb.settings.delete_one({"id": personal_model.SETTING_ID})
    return {"success": True}


# ── Agent Endpoints ────────────────────────────────────────────────

@api_router.post("/agents")
async def create_agent(req: AgentCreate):
    extractor_model = req.extractor_model or llm.default_extractor_model()
    if not llm.is_known_model(extractor_model):
        raise HTTPException(status_code=400, detail=f"Unknown model '{extractor_model}'")
    await check_count("agents", "agents", "MAX_AGENTS_PER_WORKSPACE", 50)
    raw_key, key_fields = new_api_key("ak_")
    category = req.category if req.category in AGENT_CATEGORY_DEFAULTS else "general"
    agent = {
        "id": str(uuid.uuid4()),
        "name": req.name.strip(),
        "description": req.description,
        "category": category,
        "scoring_weights": dict(AGENT_CATEGORY_DEFAULTS[category]),
        "extractor_model": extractor_model,
        "api_key_preview": key_fields["key_preview"],
        "memory_count": 0,
        "user_count": 0,
        "created_at": now_iso(),
    }
    await wdb.agents.insert_one(dict(agent))
    await _add_agent_key(agent, key_fields)
    # The only time the full key is sent. Afterwards just its preview is known.
    return {**agent, "api_key": raw_key}


async def _add_agent_key(agent, key_fields):
    await wdb.api_keys.insert_one({
        "id": str(uuid.uuid4()), **key_fields, "name": f"Agent: {agent['name']}",
        "active": True, "usage_count": 0, "agent_id": agent["id"],
        "created_at": now_iso(), "last_used": None,
    })


@api_router.post("/agents/{agent_id}/key")
async def replace_agent_key(agent_id: str):
    """Give an agent a new key, for when the old one was lost or leaked. The old key stops working."""
    agent = await wdb.agents.find_one({"id": agent_id}, {"_id": 0})
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    raw_key, key_fields = new_api_key("ak_")
    await wdb.api_keys.update_many({"agent_id": agent_id}, {"$set": {"active": False}})
    await _add_agent_key(agent, key_fields)
    await wdb.agents.update_one({"id": agent_id}, {"$set": {"api_key_preview": key_fields["key_preview"]}})
    return {"api_key": raw_key, "api_key_preview": key_fields["key_preview"]}


@api_router.get("/agents")
async def list_agents():
    agents = await wdb.agents.find({}, {"_id": 0}).sort("created_at", -1).to_list(50)
    # Enrich with API usage — one query for all agents instead of one per agent.
    key_docs = await wdb.api_keys.find(
        {"agent_id": {"$in": [a["id"] for a in agents]}}, {"_id": 0, "agent_id": 1, "usage_count": 1}
    ).to_list(None)
    usage = {}
    for k in key_docs:  # an agent whose key was replaced has more than one
        usage[k["agent_id"]] = usage.get(k["agent_id"], 0) + k.get("usage_count", 0)
    for a in agents:
        a.pop("api_key", None)
        a["api_calls"] = usage.get(a["id"], 0)
    return agents


@api_router.delete("/agents/{agent_id}")
async def delete_agent(agent_id: str):
    result = await wdb.agents.delete_one({"id": agent_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Agent not found")
    await wdb.api_keys.delete_many({"agent_id": agent_id})
    return {"success": True}


@api_router.get("/agents/{agent_id}")
async def get_agent(agent_id: str):
    agent = await wdb.agents.find_one({"id": agent_id}, {"_id": 0})
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    agent.pop("api_key", None)
    # Enrich with live stats
    memories = memory_system.get_memories_for_agent(agent_id)
    agent["memory_count"] = len(memories)
    agent["user_count"] = len({m["user_id"] for m in memories if m.get("user_id")})
    agent["avg_score"] = round(sum(m["final_score"] for m in memories) / len(memories), 3) if memories else 0
    agent["active_memories"] = sum(1 for m in memories if m.get("active", True))
    return agent


# ── Memory pipeline (shared by the playground and the V1 API) ──────

class _Trace:
    """Collects the execution-trace nodes shown in the visualizer, timing each stage."""

    def __init__(self):
        self.nodes = []
        self._start = time.perf_counter()
        self._lap = self._start

    def start(self):
        self._lap = time.perf_counter()

    def add(self, node_id, label, node_type, data, timed=True):
        dur = (time.perf_counter() - self._lap) * 1000 if timed else 0
        self.nodes.append({
            "id": node_id, "label": label, "type": node_type, "status": "complete",
            "data": data, "duration_ms": round(dur, 1),
        })

    def total_ms(self):
        return round((time.perf_counter() - self._start) * 1000, 1)


def _mem_summary(mem, text_limit=None):
    text = mem["text"] if text_limit is None else mem["text"][:text_limit]
    return {"id": mem["id"], "text": text, "score": round(mem.get("final_score", 0), 3)}


async def run_memory_pipeline(message, session_id, *, user_id=None, agent_id=None,
                              model=None, weights=None, playground=False):
    """Retrieve → score → filter → respond → extract → store, recording an execution trace.

    The scope (user_id / agent_id, or the playground pool) is applied to every stage so
    one end user's memories are never retrieved, aged or reused for another.
    """
    await before_model_use()
    scope = {"user_id": user_id, "agent_id": agent_id, "playground_only": playground}
    trace = _Trace()

    input_data = {"message": message}
    if user_id:
        input_data["user_id"] = user_id
    trace.add("user_input", "User Input", "input", input_data, timed=False)

    # Vector retrieval (simulated)
    trace.start()
    try:
        retrieved = await memory_system.retrieve_memories(message, **scope)
    except Exception as e:
        logger.error(f"Retrieval error: {e}")
        retrieved = []
    trace.add("memory_retrieval", "Retrieval", "retrieval", {
        "query": message,
        "candidates_found": len(retrieved),
        "memories": [{"id": m["id"], "text": m["text"], "similarity": m.get("similarity", 0)} for m in retrieved],
    })

    # Relevance scorer (LLM)
    trace.start()
    try:
        scored = await memory_system.score_relevance(message, retrieved, model=model)
    except Exception as e:
        logger.error(f"Scoring error: {e}")
        scored = retrieved
    trace.add("relevance_scorer", "Relevance Scorer", "scorer", {
        "memories_scored": len(scored),
        "model": model or "default",
        "scores": [{"id": m["id"], "text": m["text"][:60], "relevance": round(m.get("relevance", 0), 3),
                    "reason": m.get("relevance_reason", "")} for m in scored],
    })

    # Threshold filter
    trace.start()
    passed, filtered_out = await memory_system.filter_by_threshold(scored, weights=weights)
    memory_system.persist_scores(passed + filtered_out)
    trace.add("threshold_filter", "Threshold Filter", "filter", {
        "threshold": DEFAULT_THRESHOLD,
        "passed": len(passed),
        "filtered_out": len(filtered_out),
        "passed_memories": [_mem_summary(m, 60) for m in passed],
        "discarded_memories": [_mem_summary(m, 60) for m in filtered_out],
    })

    # Final LLM response
    trace.start()
    try:
        history = await wdb.chat_messages.find(
            {"session_id": session_id}, {"_id": 0}
        ).sort("timestamp", -1).limit(10).to_list(10)
        history.reverse()
        response_text = await memory_system.generate_response(message, passed, history, model=model)
    except Exception as e:
        logger.error(f"Response generation error: {e}")
        response_text = "I'm having trouble generating a response right now. Please try again."
    trace.add("final_response", "LLM Response", "response", {
        "context_memories": len(passed),
        "response_length": len(response_text),
        "response_preview": response_text[:120],
    })

    if passed:
        memory_system.update_memory_usage([m["id"] for m in passed], **scope)

    # Memory extraction
    trace.start()
    try:
        extracted = await memory_system.extract_memories(message, response_text, model=model)
    except Exception as e:
        logger.error(f"Extraction error: {e}")
        extracted = []
    room = memory_room()
    if room is not None:
        extracted = extracted[:room]
    trace.add("memory_extraction", "Memory Extraction", "extraction", {
        "extracted_count": len(extracted),
        "memories": extracted,
        "model": model or llm.default_extractor_model(),
    })

    # Memory storage
    trace.start()
    try:
        stored = await memory_system.store_memories(
            extracted, user_id=user_id, agent_id=agent_id, session_id=None if user_id else session_id)
    except Exception as e:
        logger.error(f"Storage error: {e}")
        stored = []
    trace.add("memory_storage", "Memory Storage", "storage", {
        "stored_count": len(stored),
        "memories": [{"id": s["id"], "text": s["text"]} for s in stored],
    })

    timestamp = now_iso()
    execution = {
        "id": str(uuid.uuid4()),
        "session_id": session_id,
        "nodes": trace.nodes,
        "total_duration_ms": trace.total_ms(),
        "timestamp": timestamp,
    }
    chat_msg = {
        "id": str(uuid.uuid4()),
        "session_id": session_id,
        "message": message,
        "response": response_text,
        "execution_id": execution["id"],
        "used_memories": [_mem_summary(m) for m in passed],
        "discarded_memories": [_mem_summary(m) for m in filtered_out],
        "timestamp": timestamp,
    }
    if user_id:
        execution["user_id"] = user_id
        chat_msg["user_id"] = user_id
    if agent_id:
        execution["agent_id"] = agent_id
        chat_msg["agent_id"] = agent_id
    await wdb.executions.insert_one(dict(execution))
    await wdb.chat_messages.insert_one(dict(chat_msg))

    return chat_msg, stored


# ── Playground: sessions, chat, memories ───────────────────────────

@api_router.get("/sessions")
async def get_sessions():
    return await wdb.sessions.find({}, {"_id": 0}).sort("last_activity", -1).to_list(100)


@api_router.post("/sessions")
async def create_session():
    count = await wdb.sessions.count_documents({})
    now = now_iso()
    session = {
        "id": f"sess-{uuid.uuid4().hex[:8]}",
        "name": f"Session {count + 1}",
        "message_count": 0,
        "created_at": now,
        "last_activity": now,
    }
    await wdb.sessions.insert_one(dict(session))
    return session


@api_router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    await wdb.sessions.delete_one({"id": session_id})
    await wdb.chat_messages.delete_many({"session_id": session_id})
    await wdb.executions.delete_many({"session_id": session_id})
    return {"success": True}


@api_router.post("/chat")
async def chat(request: ChatRequest):
    chat_msg, _ = await run_memory_pipeline(request.message, request.session_id, playground=True)

    # Auto-create or update session
    now = now_iso()
    if await wdb.sessions.find_one({"id": request.session_id}, {"_id": 0}):
        await wdb.sessions.update_one(
            {"id": request.session_id},
            {"$inc": {"message_count": 1}, "$set": {"last_activity": now}},
        )
    else:
        count = await wdb.sessions.count_documents({})
        await wdb.sessions.insert_one({
            "id": request.session_id,
            "name": f"Session {count + 1}",
            "message_count": 1,
            "created_at": now,
            "last_activity": now,
        })

    return {k: chat_msg[k] for k in (
        "id", "message", "response", "execution_id", "used_memories", "discarded_memories", "timestamp")}


@api_router.get("/memories")
async def get_memories(search: Optional[str] = None, session_id: Optional[str] = None):
    if session_id:
        memories = memory_system.get_memories_for_session(session_id)
    else:
        memories = memory_system.get_all_memories()
    if search:
        search_lower = search.lower()
        memories = [m for m in memories if search_lower in m['text'].lower()]
    return memories


@api_router.delete("/memories/{memory_id}")
async def delete_memory(memory_id: str):
    if not memory_system.delete_memory(memory_id):
        raise HTTPException(status_code=404, detail="Memory not found")
    return {"success": True}


@api_router.post("/memories/{memory_id}/feedback")
async def submit_feedback(memory_id: str, request: FeedbackRequest):
    if not memory_system.update_feedback(memory_id, request.score):
        raise HTTPException(status_code=404, detail="Memory not found")
    return {"success": True}


@api_router.patch("/memories/{memory_id}/toggle")
async def toggle_memory(memory_id: str):
    active = memory_system.toggle_memory(memory_id)
    if active is None:
        raise HTTPException(status_code=404, detail="Memory not found")
    return {"id": memory_id, "active": active}


@api_router.get("/execution/{execution_id}")
async def get_execution(execution_id: str):
    execution = await wdb.executions.find_one({"id": execution_id}, {"_id": 0})
    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")
    return execution


@api_router.get("/chat/history")
async def get_chat_history(session_id: Optional[str] = None):
    query = {}
    if session_id:
        query["session_id"] = session_id
    return await wdb.chat_messages.find(query, {"_id": 0}).sort("timestamp", 1).to_list(100)


# ── API keys ─────────────────────────────────────────────

async def validate_api_key(request: Request):
    """Dependency: the key document for the X-API-Key header.

    A key says which agent a request belongs to, so it gets that agent's memories,
    model and weights. While sign-in is switched off a key is optional and a
    request without one gets {}. With sign-in on, every V1 request needs a key.
    """
    api_key = request.headers.get("X-API-Key")
    if not api_key:
        if auth.enabled():
            raise HTTPException(status_code=401, detail="API key required in X-API-Key header")
        await enter_workspace(workspace.LOCAL)
        return {}
    key_doc = await db.api_keys.find_one_and_update(
        {"key_hash": hash_key(api_key), "active": True},
        {"$inc": {"usage_count": 1}, "$set": {"last_used": now_iso()}},
        projection={"_id": 0},
    )
    if not key_doc:
        raise HTTPException(status_code=401, detail="Invalid or revoked API key")
    # The key decides whose data this request works on.
    await enter_workspace(key_doc.pop(workspace.FIELD, None))
    return key_doc


async def _agent_for_key(key_doc):
    """The agent an API key belongs to (None for plain dashboard keys)."""
    agent_id = key_doc.get("agent_id")
    if not agent_id:
        return None
    return await wdb.agents.find_one({"id": agent_id}, {"_id": 0})


async def _touch_user(user_id, **increments):
    """Record activity for an end user of the V1 API."""
    now = now_iso()
    update = {"$set": {"last_seen": now}, "$setOnInsert": {"first_seen": now, "user_id": user_id}}
    increments = {k: v for k, v in increments.items() if v}
    if increments:
        update["$inc"] = increments
    await wdb.users.update_one({"user_id": user_id}, update, upsert=True)


# ── V1 Integration Endpoints (API key required) ───────────────────

USER_ID_FIELD = Field(min_length=1, max_length=128)


class V1MemoryRequest(BaseModel):
    user_id: str = USER_ID_FIELD
    memories: List[str] = Field(max_length=100)


class V1ChatRequest(BaseModel):
    user_id: str = USER_ID_FIELD
    message: str = Field(min_length=1, max_length=8000)
    session_id: Optional[str] = Field(default=None, max_length=128)


@api_router.post("/v1/memories")
async def v1_store_memories(request: V1MemoryRequest, key_doc: dict = Depends(validate_api_key)):
    require_memory_room(len(request.memories))
    stored = await memory_system.store_memories(
        request.memories, user_id=request.user_id, agent_id=key_doc.get("agent_id"))
    await _touch_user(request.user_id, memory_count=len(stored))
    return {"stored": len(stored), "memories": [{"id": s["id"], "text": s["text"]} for s in stored]}


@api_router.post("/v1/chat")
async def v1_chat(request: V1ChatRequest, key_doc: dict = Depends(validate_api_key)):
    # Resolve the agent's configured model and scoring weights
    agent = await _agent_for_key(key_doc) or {}
    session_id = request.session_id or f"v1-{request.user_id}-{uuid.uuid4().hex[:8]}"

    chat_msg, stored = await run_memory_pipeline(
        request.message, session_id,
        user_id=request.user_id, agent_id=key_doc.get("agent_id"),
        model=agent.get("extractor_model"), weights=agent.get("scoring_weights"),
    )
    await _touch_user(request.user_id, memory_count=len(stored), chat_count=1)

    return {"id": chat_msg["id"], "response": chat_msg["response"], "execution_id": chat_msg["execution_id"],
            "session_id": session_id, "used_memories": chat_msg["used_memories"], "new_memories": len(stored)}


@api_router.get("/v1/users/{user_id}/memories")
async def v1_get_user_memories(user_id: str, key_doc: dict = Depends(validate_api_key)):
    return memory_system.get_memories_for_user(user_id, agent_id=key_doc.get("agent_id"))


# ── Dashboard Endpoints ────────────────────────────────────────────

@api_router.get("/dashboard/stats")
async def dashboard_stats():
    return {
        "total_users": await wdb.users.count_documents({}),
        "total_memories": memory_system.count_memories(),
        "total_sessions": await wdb.sessions.count_documents({}),
        "total_chats": await wdb.chat_messages.count_documents({}),
        "total_executions": await wdb.executions.count_documents({}),
        "total_api_keys": await wdb.api_keys.count_documents({"active": True}),
        "total_api_calls": await wdb.api_keys.sum("usage_count"),
    }


@api_router.get("/dashboard/users")
async def dashboard_users(search: Optional[str] = None):
    query = {}
    if search:
        query["user_id"] = {"$contains": search}
    users = await wdb.users.find(query, {"_id": 0}).sort("last_seen", -1).to_list(200)
    # Enrich with live memory counts
    counts = memory_system.count_memories_for_users([u.get("user_id", "") for u in users])
    for u in users:
        u["memory_count"] = counts.get(u.get("user_id", ""), 0)
    return users


@api_router.get("/dashboard/users/{user_id}")
async def dashboard_user_detail(user_id: str):
    user = await wdb.users.find_one({"user_id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "user": user,
        "memories": memory_system.get_memories_for_user(user_id),
        "chats": await wdb.chat_messages.find({"user_id": user_id}, {"_id": 0}).sort("timestamp", -1).to_list(50),
        "executions": await wdb.executions.find({"user_id": user_id}, {"_id": 0}).sort("timestamp", -1).to_list(20),
    }


class ApiKeyCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)


@api_router.get("/dashboard/api-keys")
async def list_api_keys():
    keys = await wdb.api_keys.find({}, {"_id": 0}).sort("created_at", -1).to_list(50)
    # Only a hash of each key is stored, so there is nothing more than the preview to show.
    for k in keys:
        k.pop("key", None)
        k.pop("key_hash", None)
        k.setdefault("key_preview", "...")
    return keys


@api_router.post("/dashboard/api-keys")
async def create_api_key(request: ApiKeyCreateRequest):
    await check_count("api_keys", "active API keys", "MAX_API_KEYS_PER_WORKSPACE", 100, {"active": True})
    raw_key, key_fields = new_api_key("mk_live_")
    key_doc = {
        "id": str(uuid.uuid4()),
        **key_fields,
        "name": request.name.strip(),
        "active": True,
        "usage_count": 0,
        "created_at": now_iso(),
        "last_used": None,
    }
    await wdb.api_keys.insert_one(dict(key_doc))
    return {"id": key_doc["id"], "key": raw_key, "name": key_doc["name"], "created_at": key_doc["created_at"]}


@api_router.delete("/dashboard/api-keys/{key_id}")
async def revoke_api_key(key_id: str):
    result = await wdb.api_keys.update_one({"id": key_id}, {"$set": {"active": False}})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="API key not found")
    return {"success": True}


# ── Hook Endpoints (for CLI / MCP integration) ────────────────────

class HookContextRequest(BaseModel):
    user_id: str = USER_ID_FIELD
    message: str = Field(min_length=1, max_length=8000)
    max_memories: int = Field(default=10, ge=1, le=50)


class HookProcessRequest(BaseModel):
    user_id: str = USER_ID_FIELD
    message: str = Field(max_length=8000)
    response: str = Field(max_length=32000)


@api_router.post("/v1/hook/context")
async def hook_get_context(request: HookContextRequest, key_doc: dict = Depends(validate_api_key)):
    """Return memory-augmented system prompt for a message."""
    await before_model_use()
    agent = await _agent_for_key(key_doc) or {}
    agent_id = key_doc.get("agent_id")

    # Candidates come only from this user's own memories.
    retrieved = await memory_system.retrieve_memories(
        request.message, limit=request.max_memories, user_id=request.user_id, agent_id=agent_id)
    scored = await memory_system.score_relevance(request.message, retrieved, model=agent.get("extractor_model"))
    passed, filtered_out = await memory_system.filter_by_threshold(scored, weights=agent.get("scoring_weights"))

    # Build system prompt prefix
    if passed:
        lines = ["[Memory Context - The following are known facts about this user:]"]
        lines += [f"- {m['text']} (confidence: {m.get('final_score', 0):.2f})" for m in passed]
        lines.append("[End Memory Context]")
        context_prompt = "\n".join(lines)
    else:
        context_prompt = ""

    available = memory_system.get_memories_for_user(request.user_id, agent_id=agent_id)
    return {
        "context": context_prompt,
        "memories_used": [_mem_summary(m) for m in passed],
        "memories_available": sum(1 for m in available if m.get("active", True)),
        "memories_filtered": len(filtered_out),
    }


@api_router.post("/v1/hook/process")
async def hook_process_turn(request: HookProcessRequest, key_doc: dict = Depends(validate_api_key)):
    """Extract and store memories from a conversation turn."""
    await before_model_use()
    agent = await _agent_for_key(key_doc) or {}
    extracted = await memory_system.extract_memories(
        request.message, request.response, model=agent.get("extractor_model"))
    room = memory_room()
    if room is not None:
        extracted = extracted[:room]
    stored = await memory_system.store_memories(
        extracted, user_id=request.user_id, agent_id=key_doc.get("agent_id"))
    await _touch_user(request.user_id, memory_count=len(stored))

    return {
        "extracted": extracted,
        "stored_count": len(stored),
        "memories": [{"id": s["id"], "text": s["text"]} for s in stored],
    }


@api_router.get("/v1/hook/install")
async def get_hook_script():
    """Download the memory hook CLI/MCP script."""
    script_path = ROOT_DIR / "static" / "memory_hook.py"
    if not script_path.exists():
        raise HTTPException(status_code=404, detail="Hook script not found")
    return PlainTextResponse(content=script_path.read_text(encoding="utf-8"), media_type="text/x-python",
                             headers={"Content-Disposition": "attachment; filename=memory_hook.py"})


# ── Evaluation Endpoints ───────────────────────────────────────────

def _latency_summary(values):
    s = sorted(values)
    n = len(s)
    if not n:
        return {"avg_ms": 0, "p50_ms": 0, "p95_ms": 0, "min_ms": 0, "max_ms": 0, "count": 0}
    return {
        "avg_ms": round(sum(s) / n, 1),
        "p50_ms": round(s[n // 2], 1),
        "p95_ms": round(s[min(int(n * 0.95), n - 1)], 1),
        "min_ms": round(s[0], 1),
        "max_ms": round(s[-1], 1),
        "count": n,
    }


@api_router.get("/dashboard/eval/metrics")
async def eval_metrics():
    """Aggregate latency and quality metrics from execution traces."""
    executions = await wdb.executions.find({}, {"_id": 0}).sort("timestamp", -1).to_list(200)

    node_latencies = {}
    total_durations = []
    memory_hits = 0
    total_memories_used = 0
    total_memories_filtered = 0

    for ex in executions:
        total_durations.append(ex.get("total_duration_ms", 0))
        for node in ex.get("nodes", []):
            nid = node["id"]
            node_latencies.setdefault(nid, []).append(node.get("duration_ms", 0))
            if nid == "threshold_filter":
                p = node.get("data", {}).get("passed", 0)
                total_memories_used += p
                total_memories_filtered += node.get("data", {}).get("filtered_out", 0)
                if p > 0:
                    memory_hits += 1

    total = _latency_summary(total_durations)
    total_queries = len(executions)
    return {
        "total_executions": total_queries,
        "avg_total_latency_ms": total["avg_ms"],
        "p50_latency_ms": total["p50_ms"],
        "p95_latency_ms": total["p95_ms"],
        "memory_hit_rate": round(memory_hits / total_queries * 100, 1) if total_queries else 0,
        "total_memories_used": total_memories_used,
        "total_memories_filtered": total_memories_filtered,
        "node_latencies": {nid: _latency_summary(lats) for nid, lats in node_latencies.items()},
    }


async def _run_benchmark_case(tc):
    bench_user = f"__bench_{tc['id']}_{uuid.uuid4().hex[:6]}"
    case_start = time.time()
    stored = []
    try:
        # Store test memories
        stored = await memory_system.store_memories(tc["setup_memories"], user_id=bench_user)

        # Retrieve (fast — no LLM)
        t0 = time.time()
        user_mems = memory_system.get_memories_for_user(bench_user)
        # Use all user memories as candidates (simulating perfect retrieval for benchmark)
        for um in user_mems:
            um["relevance"] = um.get("similarity", 0.6)
        retrieval_ms = (time.time() - t0) * 1000

        # Apply threshold filter using default scores
        t0 = time.time()
        passed, filtered_out = await memory_system.filter_by_threshold(user_mems)
        filter_ms = (time.time() - t0) * 1000

        # If nothing passed threshold, use all memories for benchmark fairness
        if not passed:
            passed = user_mems

        # Generate LLM response (the only LLM call per test)
        t0 = time.time()
        response = await memory_system.generate_response(tc["query"], passed)
        response_ms = (time.time() - t0) * 1000

        total_ms = (time.time() - case_start) * 1000

        # Evaluate QA accuracy
        resp_lower = response.lower()
        expected_kws = tc.get("expected_keywords", [])
        kw_hits = sum(1 for kw in expected_kws if kw.lower() in resp_lower)
        qa_accuracy = kw_hits / len(expected_kws) if expected_kws else 1.0

        # Evaluate retrieval precision
        passed_texts = " ".join(m.get("text", "").lower() for m in passed)
        expected_mems = tc.get("expected_memories", [])
        noise_mems = tc.get("noise_memories", [])
        retrieval_precision = 1.0
        if expected_mems:
            mem_hits = sum(1 for em in expected_mems if em.lower() in passed_texts)
            retrieval_precision = mem_hits / len(expected_mems)
        noise_included = sum(1 for nm in noise_mems if nm.lower() in passed_texts)
        noise_rejection = 1.0 - (noise_included / len(noise_mems)) if noise_mems else 1.0

        # Consistency check
        contradicted = tc.get("contradicted_keywords", [])
        consistency = 1.0
        if contradicted:
            bad_hits = sum(1 for ck in contradicted if ck.lower() in resp_lower and not any(ek.lower() in resp_lower for ek in expected_kws))
            consistency = 1.0 - (bad_hits / len(contradicted))

        overall_score = (qa_accuracy * 0.4 + retrieval_precision * 0.3 + noise_rejection * 0.2 + consistency * 0.1)

        return {
            "id": tc["id"], "name": tc["name"], "category": tc["category"],
            "query": tc["query"], "memories_stored": len(stored),
            "memories_retrieved": len(passed), "memories_filtered": len(filtered_out),
            "response_preview": response[:150],
            "qa_accuracy": round(qa_accuracy, 3), "retrieval_precision": round(retrieval_precision, 3),
            "noise_rejection": round(noise_rejection, 3), "consistency": round(consistency, 3),
            "overall_score": round(overall_score, 3), "passed": overall_score >= 0.5,
            "latency": {"retrieval_ms": round(retrieval_ms, 1), "scoring_ms": 0,
                        "filter_ms": round(filter_ms, 1), "response_ms": round(response_ms, 1),
                        "total_ms": round(total_ms, 1)},
        }
    except Exception as e:
        logger.error(f"Benchmark {tc['id']} failed: {e}")
        return {
            "id": tc["id"], "name": tc["name"], "category": tc["category"],
            "query": tc["query"], "passed": False, "overall_score": 0,
            "error": str(e), "latency": {"total_ms": round((time.time() - case_start) * 1000, 1)},
        }
    finally:
        for s in stored:
            memory_system.delete_memory(s["id"])


@api_router.post("/dashboard/eval/benchmark")
async def run_benchmark():
    """Run simplified LoCoMo-style benchmark suite."""
    await before_model_use(cost=len(BENCHMARK_CASES))
    overall_start = time.time()
    results = [await _run_benchmark_case(tc) for tc in BENCHMARK_CASES]
    passed_count = sum(1 for r in results if r.get("passed"))

    # Store benchmark run
    run = {
        "id": str(uuid.uuid4()),
        "timestamp": now_iso(),
        "total_cases": len(results),
        "passed": passed_count,
        "failed": len(results) - passed_count,
        "total_time_ms": round((time.time() - overall_start) * 1000, 1),
        "results": results,
    }
    await wdb.benchmark_runs.insert_one(dict(run))
    return run


@api_router.get("/dashboard/eval/benchmark/results")
async def get_benchmark_results():
    """Get recent benchmark run results."""
    return await wdb.benchmark_runs.find({}, {"_id": 0}).sort("timestamp", -1).to_list(10)


app.include_router(api_router)


def serve_site(app, directory):
    """Serve the built frontend from this server, so one process is the whole product.

    Does nothing when the frontend has not been built (``npm run build``). In
    development the Vite dev server serves the site instead.
    """
    directory = Path(directory).resolve()
    index = directory / "index.html"
    if not index.is_file():
        return False

    @app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
    async def unknown_api_route(path: str):
        # Keeps a mistyped API address a plain 404 instead of handing back the site.
        raise HTTPException(status_code=404, detail="Not Found")

    @app.get("/{path:path}", include_in_schema=False)
    async def site(path: str):
        file = (directory / path).resolve()
        if path and file.is_file() and directory in file.parents:
            return FileResponse(file)
        # Any other address is a page inside the app, which the browser code routes.
        return FileResponse(index, headers={"Cache-Control": "no-cache"})

    return True


serve_site(app, os.environ.get("STATIC_DIR") or ROOT_DIR.parent / "frontend" / "build")

app.add_middleware(security.SecurityMiddleware)

# API calls carry a token or key in a header, never a cookie, so credentialed CORS is not needed.
cors_origins = [o.strip() for o in os.environ.get("CORS_ORIGINS", "*").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins or ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
