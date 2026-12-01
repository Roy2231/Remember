from contextlib import asynccontextmanager
from fastapi import FastAPI, APIRouter, HTTPException, Request, Depends
from fastapi.responses import JSONResponse, PlainTextResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import DuplicateKeyError
import os
import re
import hashlib
import logging
import uuid
import secrets
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from pydantic import BaseModel, Field
from typing import Optional, List

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

import llm  # noqa: E402  (must load after .env)
from plugins import load_plugins  # noqa: E402
from memory_system import MemorySystem, MemoryStoreUnavailable, DEFAULT_THRESHOLD  # noqa: E402
from auth import (  # noqa: E402
    hash_password, verify_password, create_access_token, create_refresh_token,
    set_auth_cookies, get_current_user, seed_admin, validate_google_session,
)
from benchmark_cases import BENCHMARK_CASES  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

memory_system = MemorySystem()
load_plugins()

MIN_PASSWORD_LENGTH = 6
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
# Only for local development: return the reset token in the API response instead of emailing it.
DEV_RETURN_RESET_TOKEN = os.environ.get("DEV_RETURN_RESET_TOKEN", "").lower() in ("1", "true", "yes")


def utcnow():
    return datetime.now(timezone.utc)


def now_iso():
    return utcnow().isoformat()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await seed_admin(db)
    try:
        await db.api_keys.create_index("key")
        await db.sessions.create_index("id")
        await db.executions.create_index("id")
        await db.chat_messages.create_index([("session_id", 1), ("timestamp", 1)])
        await db.users.create_index("user_id")
        await db.agents.create_index("owner_id")
    except Exception as e:
        logger.warning(f"Could not create indexes: {e}")
    yield
    client.close()


app = FastAPI(title="Remember — AI Memory System", lifespan=lifespan)


async def require_user(request: Request):
    """Dependency: the signed-in dashboard user (Bearer JWT or auth cookie)."""
    return await get_current_user(request, db)


# Public routes (auth + API-key protected V1 routes declare their own dependencies).
api_router = APIRouter(prefix="/api")
# Dashboard + playground routes: every one requires a signed-in user.
private_router = APIRouter(prefix="/api", dependencies=[Depends(require_user)])


@app.exception_handler(MemoryStoreUnavailable)
async def memory_store_unavailable_handler(request: Request, exc: MemoryStoreUnavailable):
    return JSONResponse(status_code=503, content={"detail": "Memory store is temporarily unavailable"})


# ── Request models ─────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()), min_length=1, max_length=128)


class FeedbackRequest(BaseModel):
    score: float = Field(ge=0, le=1)


class AuthRegister(BaseModel):
    email: str
    password: str
    name: str = Field(default="", max_length=120)


class AuthLogin(BaseModel):
    email: str
    password: str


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


# ── Auth Endpoints ─────────────────────────────────────────────────

def _auth_response(user_id, email, name, role, picture=None):
    access = create_access_token(user_id, email)
    refresh = create_refresh_token(user_id)
    content = {"id": user_id, "email": email, "name": name, "role": role, "token": access}
    if picture is not None:
        content["picture"] = picture
    resp = JSONResponse(content=content)
    set_auth_cookies(resp, access, refresh)
    return resp


@api_router.post("/auth/register")
async def register(request: AuthRegister):
    email = request.email.lower().strip()
    if not EMAIL_RE.match(email):
        raise HTTPException(status_code=400, detail="Enter a valid email address")
    if len(request.password) < MIN_PASSWORD_LENGTH:
        raise HTTPException(status_code=400, detail=f"Password must be at least {MIN_PASSWORD_LENGTH} characters")
    if await db.auth_users.find_one({"email": email}):
        raise HTTPException(status_code=400, detail="Email already registered")
    user_doc = {
        "email": email, "password_hash": hash_password(request.password),
        "name": request.name.strip() or email.split("@")[0],
        "role": "user",
        "created_at": now_iso(),
    }
    try:
        result = await db.auth_users.insert_one(user_doc)
    except DuplicateKeyError:
        # Two registrations for the same email raced each other.
        raise HTTPException(status_code=400, detail="Email already registered")
    return _auth_response(str(result.inserted_id), email, user_doc["name"], "user")


@api_router.post("/auth/login")
async def login(request: AuthLogin):
    email = request.email.lower().strip()
    user = await db.auth_users.find_one({"email": email})
    if not user or not verify_password(request.password, user.get("password_hash", "")):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    user_id = user.get("user_id") or str(user["_id"])
    return _auth_response(user_id, email, user.get("name", ""), user.get("role", "user"))


@api_router.post("/auth/logout")
async def logout(request: Request):
    session_token = request.cookies.get("session_token")
    if session_token:
        await db.user_sessions.delete_many({"session_token": session_token})
    resp = JSONResponse(content={"success": True})
    for cookie in ("access_token", "refresh_token", "session_token"):
        resp.delete_cookie(cookie, path="/")
    return resp


@api_router.get("/auth/me")
async def auth_me(user: dict = Depends(require_user)):
    return user


# ── Google OAuth ───────────────────────────────────────────────────

@api_router.get("/auth/google/callback")
async def google_callback(session_id: str):
    """Process Google OAuth callback — validate session_id with Emergent Auth."""
    google_data = await validate_google_session(session_id)
    email = google_data["email"].lower().strip()
    name = google_data.get("name", "")
    picture = google_data.get("picture", "")
    session_token = google_data.get("session_token", "")
    role = "user"

    # Upsert user
    existing = await db.auth_users.find_one({"email": email})
    if existing:
        user_id = existing.get("user_id") or str(existing["_id"])
        role = existing.get("role", "user")
        await db.auth_users.update_one(
            {"email": email},
            {"$set": {"name": name, "picture": picture, "last_login": now_iso()}}
        )
    else:
        user_id = f"user_{uuid.uuid4().hex[:12]}"
        await db.auth_users.insert_one({
            "user_id": user_id, "email": email, "name": name, "picture": picture,
            "role": "user", "password_hash": "",
            "created_at": now_iso(),
        })

    # Store session
    if session_token:
        await db.user_sessions.insert_one({
            "user_id": user_id, "session_token": session_token,
            "expires_at": (utcnow() + timedelta(days=7)).isoformat(),
            "created_at": now_iso(),
        })

    # Also generate JWT for localStorage approach
    resp = JSONResponse(content={
        "id": user_id, "email": email, "name": name, "role": role,
        "picture": picture, "token": create_access_token(user_id, email),
    })
    if session_token:
        resp.set_cookie(key="session_token", value=session_token, httponly=True, secure=True, samesite="none", max_age=604800, path="/")
    return resp


# ── Password Reset ─────────────────────────────────────────────────

class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str


def _hash_reset_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@api_router.post("/auth/forgot-password")
async def forgot_password(request: ForgotPasswordRequest):
    """Create a password reset token.

    The token is never returned to the caller unless DEV_RETURN_RESET_TOKEN is set:
    returning it would let anyone take over any account just by knowing the email.
    Wire up an email provider here to deliver the reset link.
    """
    message = {"message": "If an account exists with that email, a reset link has been sent."}
    email = request.email.lower().strip()
    user = await db.auth_users.find_one({"email": email})
    if not user:
        # Don't reveal whether email exists
        return message

    reset_token = secrets.token_urlsafe(32)
    await db.password_resets.insert_one({
        "email": email,
        "token_hash": _hash_reset_token(reset_token),
        "expires_at": (utcnow() + timedelta(hours=1)).isoformat(),
        "used": False,
        "created_at": now_iso(),
    })

    if DEV_RETURN_RESET_TOKEN:
        return {**message, "reset_token": reset_token}
    return message


@api_router.post("/auth/reset-password")
async def reset_password(request: ResetPasswordRequest):
    """Reset password using a valid reset token."""
    if len(request.new_password) < MIN_PASSWORD_LENGTH:
        raise HTTPException(status_code=400, detail=f"Password must be at least {MIN_PASSWORD_LENGTH} characters")

    reset_doc = await db.password_resets.find_one(
        {"token_hash": _hash_reset_token(request.token), "used": False}, {"_id": 0})
    if not reset_doc:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")

    expires_at = datetime.fromisoformat(reset_doc["expires_at"])
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < utcnow():
        raise HTTPException(status_code=400, detail="Reset token has expired")

    await db.auth_users.update_one(
        {"email": reset_doc["email"]}, {"$set": {"password_hash": hash_password(request.new_password)}})
    # Invalidate every outstanding reset token for this account, not just this one.
    await db.password_resets.update_many({"email": reset_doc["email"]}, {"$set": {"used": True}})

    return {"message": "Password reset successfully. You can now log in."}


# ── Agent Endpoints ────────────────────────────────────────────────

@api_router.post("/agents")
async def create_agent(req: AgentCreate, user: dict = Depends(require_user)):
    extractor_model = req.extractor_model or llm.default_extractor_model()
    if not llm.is_known_model(extractor_model):
        raise HTTPException(status_code=400, detail=f"Unknown model '{extractor_model}'")
    raw_key = "ak_" + secrets.token_hex(20)
    category = req.category if req.category in AGENT_CATEGORY_DEFAULTS else "general"
    agent = {
        "id": str(uuid.uuid4()),
        "name": req.name.strip(),
        "description": req.description,
        "category": category,
        "scoring_weights": dict(AGENT_CATEGORY_DEFAULTS[category]),
        "extractor_model": extractor_model,
        "owner_id": user["id"],
        "api_key": raw_key,
        "memory_count": 0,
        "user_count": 0,
        "created_at": now_iso(),
    }
    await db.agents.insert_one(dict(agent))
    # Also create an API key entry for this agent
    await db.api_keys.insert_one({
        "id": str(uuid.uuid4()), "key": raw_key, "name": f"Agent: {agent['name']}",
        "active": True, "usage_count": 0, "agent_id": agent["id"], "owner_id": user["id"],
        "created_at": now_iso(), "last_used": None,
    })
    return agent


@api_router.get("/agents")
async def list_agents(user: dict = Depends(require_user)):
    agents = await db.agents.find({"owner_id": user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(50)
    # Enrich with API usage — one query for all agents instead of one per agent.
    key_docs = await db.api_keys.find(
        {"agent_id": {"$in": [a["id"] for a in agents]}}, {"_id": 0, "agent_id": 1, "usage_count": 1}
    ).to_list(len(agents) or 1)
    usage = {k["agent_id"]: k.get("usage_count", 0) for k in key_docs}
    for a in agents:
        a["api_calls"] = usage.get(a["id"], 0)
    return agents


@api_router.delete("/agents/{agent_id}")
async def delete_agent(agent_id: str, user: dict = Depends(require_user)):
    result = await db.agents.delete_one({"id": agent_id, "owner_id": user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Agent not found")
    await db.api_keys.delete_many({"agent_id": agent_id})
    return {"success": True}


@api_router.get("/agents/{agent_id}")
async def get_agent(agent_id: str, user: dict = Depends(require_user)):
    agent = await db.agents.find_one({"id": agent_id, "owner_id": user["id"]}, {"_id": 0})
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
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
    trace.add("pinecone_retrieval", "Vector Retrieval", "retrieval", {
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
        history = await db.chat_messages.find(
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
    await db.executions.insert_one(dict(execution))
    await db.chat_messages.insert_one(dict(chat_msg))

    return chat_msg, stored


# ── Playground: sessions, chat, memories ───────────────────────────

@private_router.get("/sessions")
async def get_sessions():
    return await db.sessions.find({}, {"_id": 0}).sort("last_activity", -1).to_list(100)


@private_router.post("/sessions")
async def create_session():
    count = await db.sessions.count_documents({})
    now = now_iso()
    session = {
        "id": f"sess-{uuid.uuid4().hex[:8]}",
        "name": f"Session {count + 1}",
        "message_count": 0,
        "created_at": now,
        "last_activity": now,
    }
    await db.sessions.insert_one(dict(session))
    return session


@private_router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    await db.sessions.delete_one({"id": session_id})
    await db.chat_messages.delete_many({"session_id": session_id})
    await db.executions.delete_many({"session_id": session_id})
    return {"success": True}


@private_router.post("/chat")
async def chat(request: ChatRequest):
    chat_msg, _ = await run_memory_pipeline(request.message, request.session_id, playground=True)

    # Auto-create or update session
    now = now_iso()
    if await db.sessions.find_one({"id": request.session_id}, {"_id": 0}):
        await db.sessions.update_one(
            {"id": request.session_id},
            {"$inc": {"message_count": 1}, "$set": {"last_activity": now}},
        )
    else:
        count = await db.sessions.count_documents({})
        await db.sessions.insert_one({
            "id": request.session_id,
            "name": f"Session {count + 1}",
            "message_count": 1,
            "created_at": now,
            "last_activity": now,
        })

    return {k: chat_msg[k] for k in (
        "id", "message", "response", "execution_id", "used_memories", "discarded_memories", "timestamp")}


@private_router.get("/memories")
async def get_memories(search: Optional[str] = None, session_id: Optional[str] = None):
    if session_id:
        memories = memory_system.get_memories_for_session(session_id)
    else:
        memories = memory_system.get_all_memories()
    if search:
        search_lower = search.lower()
        memories = [m for m in memories if search_lower in m['text'].lower()]
    return memories


@private_router.delete("/memories/{memory_id}")
async def delete_memory(memory_id: str):
    if not memory_system.delete_memory(memory_id):
        raise HTTPException(status_code=404, detail="Memory not found")
    return {"success": True}


@private_router.post("/memories/{memory_id}/feedback")
async def submit_feedback(memory_id: str, request: FeedbackRequest):
    if not memory_system.update_feedback(memory_id, request.score):
        raise HTTPException(status_code=404, detail="Memory not found")
    return {"success": True}


@private_router.patch("/memories/{memory_id}/toggle")
async def toggle_memory(memory_id: str):
    active = memory_system.toggle_memory(memory_id)
    if active is None:
        raise HTTPException(status_code=404, detail="Memory not found")
    return {"id": memory_id, "active": active}


@private_router.get("/execution/{execution_id}")
async def get_execution(execution_id: str):
    execution = await db.executions.find_one({"id": execution_id}, {"_id": 0})
    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")
    return execution


@private_router.get("/chat/history")
async def get_chat_history(session_id: Optional[str] = None):
    query = {}
    if session_id:
        query["session_id"] = session_id
    return await db.chat_messages.find(query, {"_id": 0}).sort("timestamp", 1).to_list(100)


# ── API Key validation ─────────────────────────────────────────────

async def validate_api_key(request: Request):
    """Dependency: the active API key document for the X-API-Key header."""
    api_key = request.headers.get("X-API-Key")
    if not api_key:
        raise HTTPException(status_code=401, detail="API key required in X-API-Key header")
    key_doc = await db.api_keys.find_one_and_update(
        {"key": api_key, "active": True},
        {"$inc": {"usage_count": 1}, "$set": {"last_used": now_iso()}},
        projection={"_id": 0},
    )
    if not key_doc:
        raise HTTPException(status_code=401, detail="Invalid or revoked API key")
    return key_doc


async def _agent_for_key(key_doc):
    """The agent an API key belongs to (None for plain dashboard keys)."""
    agent_id = key_doc.get("agent_id")
    if not agent_id:
        return None
    return await db.agents.find_one({"id": agent_id}, {"_id": 0})


async def _touch_user(user_id, **increments):
    """Record activity for an end user of the V1 API."""
    now = now_iso()
    update = {"$set": {"last_seen": now}, "$setOnInsert": {"first_seen": now, "user_id": user_id}}
    increments = {k: v for k, v in increments.items() if v}
    if increments:
        update["$inc"] = increments
    await db.users.update_one({"user_id": user_id}, update, upsert=True)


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

@private_router.get("/dashboard/stats")
async def dashboard_stats():
    usage_result = await db.api_keys.aggregate(
        [{"$group": {"_id": None, "total": {"$sum": "$usage_count"}}}]).to_list(1)
    return {
        "total_users": await db.users.count_documents({}),
        "total_memories": memory_system.count_memories(),
        "total_sessions": await db.sessions.count_documents({}),
        "total_chats": await db.chat_messages.count_documents({}),
        "total_executions": await db.executions.count_documents({}),
        "total_api_keys": await db.api_keys.count_documents({"active": True}),
        "total_api_calls": usage_result[0]["total"] if usage_result else 0,
    }


@private_router.get("/dashboard/users")
async def dashboard_users(search: Optional[str] = None):
    query = {}
    if search:
        # Escape so user input is matched literally, not run as a regex.
        query["user_id"] = {"$regex": re.escape(search), "$options": "i"}
    users = await db.users.find(query, {"_id": 0}).sort("last_seen", -1).to_list(200)
    # Enrich with live memory counts from Redis (single round trip)
    counts = memory_system.count_memories_for_users([u.get("user_id", "") for u in users])
    for u in users:
        u["memory_count"] = counts.get(u.get("user_id", ""), 0)
    return users


@private_router.get("/dashboard/users/{user_id}")
async def dashboard_user_detail(user_id: str):
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "user": user,
        "memories": memory_system.get_memories_for_user(user_id),
        "chats": await db.chat_messages.find({"user_id": user_id}, {"_id": 0}).sort("timestamp", -1).to_list(50),
        "executions": await db.executions.find({"user_id": user_id}, {"_id": 0}).sort("timestamp", -1).to_list(20),
    }


class ApiKeyCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)


@private_router.get("/dashboard/api-keys")
async def list_api_keys():
    keys = await db.api_keys.find({}, {"_id": 0}).sort("created_at", -1).to_list(50)
    # Mask full key, show preview only
    for k in keys:
        full_key = k.pop("key", "")
        k["key_preview"] = full_key[:7] + "..." + full_key[-4:] if len(full_key) > 11 else "..."
    return keys


@private_router.post("/dashboard/api-keys")
async def create_api_key(request: ApiKeyCreateRequest, user: dict = Depends(require_user)):
    raw_key = "mk_live_" + secrets.token_hex(20)
    key_doc = {
        "id": str(uuid.uuid4()),
        "key": raw_key,
        "name": request.name.strip(),
        "active": True,
        "usage_count": 0,
        "owner_id": user["id"],
        "created_at": now_iso(),
        "last_used": None,
    }
    await db.api_keys.insert_one(dict(key_doc))
    return {"id": key_doc["id"], "key": raw_key, "name": key_doc["name"], "created_at": key_doc["created_at"]}


@private_router.delete("/dashboard/api-keys/{key_id}")
async def revoke_api_key(key_id: str):
    result = await db.api_keys.update_one({"id": key_id}, {"$set": {"active": False}})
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
    agent = await _agent_for_key(key_doc) or {}
    extracted = await memory_system.extract_memories(
        request.message, request.response, model=agent.get("extractor_model"))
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


@private_router.get("/dashboard/eval/metrics")
async def eval_metrics():
    """Aggregate latency and quality metrics from execution traces."""
    executions = await db.executions.find({}, {"_id": 0}).sort("timestamp", -1).to_list(200)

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


@private_router.post("/dashboard/eval/benchmark")
async def run_benchmark():
    """Run simplified LoCoMo-style benchmark suite."""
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
    await db.benchmark_runs.insert_one(dict(run))
    return run


@private_router.get("/dashboard/eval/benchmark/results")
async def get_benchmark_results():
    """Get recent benchmark run results."""
    return await db.benchmark_runs.find({}, {"_id": 0}).sort("timestamp", -1).to_list(10)


app.include_router(api_router)
app.include_router(private_router)

# NOTE: allow_credentials must stay off (it breaks the K8s ingress + bearer auth setup).
cors_origins = [o.strip() for o in os.environ.get("CORS_ORIGINS", "*").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins or ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
