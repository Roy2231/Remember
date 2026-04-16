from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from pydantic import BaseModel, Field
from typing import Optional
from memory_system import MemorySystem

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

app = FastAPI()
api_router = APIRouter(prefix="/api")

memory_system = MemorySystem()

logger = logging.getLogger(__name__)


class ChatRequest(BaseModel):
    message: str
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))


class FeedbackRequest(BaseModel):
    score: float


@api_router.get("/")
async def root():
    return {"message": "AI Memory System API"}


# ── Session endpoints ──────────────────────────────────────────────

@api_router.get("/sessions")
async def get_sessions():
    sessions = await db.sessions.find({}, {"_id": 0}).sort("last_activity", -1).to_list(100)
    return sessions


@api_router.post("/sessions")
async def create_session():
    count = await db.sessions.count_documents({})
    session_id = f"sess-{uuid.uuid4().hex[:8]}"
    session = {
        "id": session_id,
        "name": f"Session {count + 1}",
        "message_count": 0,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "last_activity": datetime.now(timezone.utc).isoformat(),
    }
    await db.sessions.insert_one(dict(session))
    return session


@api_router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    await db.sessions.delete_one({"id": session_id})
    await db.chat_messages.delete_many({"session_id": session_id})
    await db.executions.delete_many({"session_id": session_id})
    return {"success": True}


@api_router.post("/chat")
async def chat(request: ChatRequest):
    execution_id = str(uuid.uuid4())
    msg_id = str(uuid.uuid4())
    nodes = []
    start_time = datetime.now(timezone.utc)

    # Node 1: User Input
    nodes.append({
        "id": "user_input",
        "label": "User Input",
        "type": "input",
        "status": "complete",
        "data": {"message": request.message},
        "duration_ms": 0
    })

    # Node 2: Vector Retrieval (simulated Pinecone)
    t = datetime.now(timezone.utc)
    try:
        retrieved = await memory_system.retrieve_memories(request.message)
    except Exception as e:
        logger.error(f"Retrieval error: {e}")
        retrieved = []
    dur = (datetime.now(timezone.utc) - t).total_seconds() * 1000
    nodes.append({
        "id": "pinecone_retrieval",
        "label": "Vector Retrieval",
        "type": "retrieval",
        "status": "complete",
        "data": {
            "query": request.message,
            "candidates_found": len(retrieved),
            "memories": [{"id": m["id"], "text": m["text"], "similarity": m.get("similarity", 0)} for m in retrieved]
        },
        "duration_ms": round(dur, 1)
    })

    # Node 3: Relevance Scorer (LLM)
    t = datetime.now(timezone.utc)
    try:
        scored = await memory_system.score_relevance(request.message, retrieved)
    except Exception as e:
        logger.error(f"Scoring error: {e}")
        scored = retrieved
    dur = (datetime.now(timezone.utc) - t).total_seconds() * 1000
    nodes.append({
        "id": "relevance_scorer",
        "label": "Relevance Scorer",
        "type": "scorer",
        "status": "complete",
        "data": {
            "memories_scored": len(scored),
            "scores": [{"id": m["id"], "text": m["text"][:60], "relevance": round(m.get("relevance", 0), 3), "reason": m.get("relevance_reason", "")} for m in scored]
        },
        "duration_ms": round(dur, 1)
    })

    # Node 4: Threshold Filter
    t = datetime.now(timezone.utc)
    passed, filtered_out = await memory_system.filter_by_threshold(scored)
    dur = (datetime.now(timezone.utc) - t).total_seconds() * 1000
    nodes.append({
        "id": "threshold_filter",
        "label": "Threshold Filter",
        "type": "filter",
        "status": "complete",
        "data": {
            "threshold": 0.42,
            "passed": len(passed),
            "filtered_out": len(filtered_out),
            "passed_memories": [{"id": m["id"], "text": m["text"][:60], "score": round(m.get("final_score", 0), 3)} for m in passed],
            "discarded_memories": [{"id": m["id"], "text": m["text"][:60], "score": round(m.get("final_score", 0), 3)} for m in filtered_out]
        },
        "duration_ms": round(dur, 1)
    })

    # Node 5: Final LLM Response
    t = datetime.now(timezone.utc)
    try:
        history = await db.chat_messages.find(
            {"session_id": request.session_id}, {"_id": 0}
        ).sort("timestamp", -1).limit(10).to_list(10)
        history.reverse()
        response_text = await memory_system.generate_response(request.message, passed, history)
    except Exception as e:
        logger.error(f"Response generation error: {e}")
        response_text = "I'm having trouble generating a response right now. Please try again."
    dur = (datetime.now(timezone.utc) - t).total_seconds() * 1000
    nodes.append({
        "id": "final_response",
        "label": "LLM Response",
        "type": "response",
        "status": "complete",
        "data": {
            "context_memories": len(passed),
            "response_length": len(response_text),
            "response_preview": response_text[:120]
        },
        "duration_ms": round(dur, 1)
    })

    # Update usage for memories that were used
    if passed:
        memory_system.update_memory_usage([m["id"] for m in passed])

    # Node 6: Memory Extraction
    t = datetime.now(timezone.utc)
    try:
        extracted = await memory_system.extract_memories(request.message, response_text)
    except Exception as e:
        logger.error(f"Extraction error: {e}")
        extracted = []
    dur = (datetime.now(timezone.utc) - t).total_seconds() * 1000
    nodes.append({
        "id": "memory_extraction",
        "label": "Memory Extraction",
        "type": "extraction",
        "status": "complete",
        "data": {
            "extracted_count": len(extracted),
            "memories": extracted
        },
        "duration_ms": round(dur, 1)
    })

    # Node 7: Memory Storage
    t = datetime.now(timezone.utc)
    try:
        stored = await memory_system.store_memories(extracted)
    except Exception as e:
        logger.error(f"Storage error: {e}")
        stored = []
    dur = (datetime.now(timezone.utc) - t).total_seconds() * 1000
    nodes.append({
        "id": "memory_storage",
        "label": "Memory Storage",
        "type": "storage",
        "status": "complete",
        "data": {
            "stored_count": len(stored),
            "memories": [{"id": s["id"], "text": s["text"]} for s in stored]
        },
        "duration_ms": round(dur, 1)
    })

    total_dur = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000

    # Build execution trace
    execution = {
        "id": execution_id,
        "session_id": request.session_id,
        "nodes": nodes,
        "total_duration_ms": round(total_dur, 1),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    await db.executions.insert_one(dict(execution))

    used_mems = [{"id": m["id"], "text": m["text"], "score": round(m.get("final_score", 0), 3)} for m in passed]
    discarded_mems = [{"id": m["id"], "text": m["text"], "score": round(m.get("final_score", 0), 3)} for m in filtered_out]

    chat_msg = {
        "id": msg_id,
        "session_id": request.session_id,
        "message": request.message,
        "response": response_text,
        "execution_id": execution_id,
        "used_memories": used_mems,
        "discarded_memories": discarded_mems,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    await db.chat_messages.insert_one(dict(chat_msg))

    # Auto-create or update session
    existing_session = await db.sessions.find_one({"id": request.session_id}, {"_id": 0})
    if not existing_session:
        count = await db.sessions.count_documents({})
        await db.sessions.insert_one({
            "id": request.session_id,
            "name": f"Session {count + 1}",
            "message_count": 1,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "last_activity": datetime.now(timezone.utc).isoformat(),
        })
    else:
        await db.sessions.update_one(
            {"id": request.session_id},
            {"$inc": {"message_count": 1}, "$set": {"last_activity": datetime.now(timezone.utc).isoformat()}},
        )

    return {
        "id": msg_id,
        "message": request.message,
        "response": response_text,
        "execution_id": execution_id,
        "used_memories": used_mems,
        "discarded_memories": discarded_mems,
        "timestamp": chat_msg["timestamp"]
    }


@api_router.get("/memories")
async def get_memories(search: Optional[str] = None):
    memories = memory_system.get_all_memories()
    if search:
        search_lower = search.lower()
        memories = [m for m in memories if search_lower in m['text'].lower()]
    return memories


@api_router.delete("/memories/{memory_id}")
async def delete_memory(memory_id: str):
    memory_system.delete_memory(memory_id)
    return {"success": True}


@api_router.post("/memories/{memory_id}/feedback")
async def submit_feedback(memory_id: str, request: FeedbackRequest):
    memory_system.update_feedback(memory_id, request.score)
    return {"success": True}


@api_router.patch("/memories/{memory_id}/toggle")
async def toggle_memory(memory_id: str):
    active = memory_system.toggle_memory(memory_id)
    return {"id": memory_id, "active": active}


@api_router.get("/execution/{execution_id}")
async def get_execution(execution_id: str):
    execution = await db.executions.find_one({"id": execution_id}, {"_id": 0})
    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")
    return execution


@api_router.get("/chat/history")
async def get_chat_history(session_id: Optional[str] = None):
    query = {}
    if session_id:
        query["session_id"] = session_id
    messages = await db.chat_messages.find(query, {"_id": 0}).sort("timestamp", 1).to_list(100)
    return messages


app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
