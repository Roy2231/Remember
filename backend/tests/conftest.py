"""Test harness: runs the real FastAPI app against in-memory Mongo + Redis and a fake LLM.

No network, no Redis server, no MongoDB and no LLM key are needed:

    pip install -r requirements-dev.txt
    pytest backend/tests
"""
import json
import os
import sys
import types
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

os.environ.update({
    "MONGO_URL": "mongodb://localhost:27017",
    "DB_NAME": "remember_test",
    "JWT_SECRET": "test-secret-test-secret-test-secret-123",
    "ADMIN_EMAIL": "admin@example.com",
    "ADMIN_PASSWORD": "admin-test-password",
    "EMERGENT_LLM_KEY": "test-key",
})
os.environ.pop("DEV_RETURN_RESET_TOKEN", None)


class FakeLLM:
    """Scriptable stand-in for the LLM. Tests tweak the attributes to steer replies."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.calls = []            # (kind, system_message, user_text)
        self.extracted = []        # what the extractor "finds" in a turn
        self.relevance = 0.9       # float, or callable(user_text) -> float
        self.reply = "Fake reply"

    def respond(self, kind, system_message, text):
        self.calls.append((kind, system_message, text))
        if kind == "scorer":
            score = self.relevance(text) if callable(self.relevance) else self.relevance
            return json.dumps({"score": score, "reason": "test"})
        if kind == "extractor":
            return "```json\n" + json.dumps(self.extracted) + "\n```"
        return self.reply

    def kinds(self):
        return [c[0] for c in self.calls]


fake_llm = FakeLLM()


class _UserMessage:
    def __init__(self, text):
        self.text = text


class _LlmChat:
    def __init__(self, api_key=None, session_id="", system_message=""):
        self.kind = session_id.split("-", 1)[0]
        self.system_message = system_message

    def with_model(self, provider, model):
        self.provider, self.model = provider, model
        return self

    async def send_message(self, message):
        return fake_llm.respond(self.kind, self.system_message, message.text)


# Stub the private `emergentintegrations` package before the app imports it.
_pkg = types.ModuleType("emergentintegrations")
_llm = types.ModuleType("emergentintegrations.llm")
_chat = types.ModuleType("emergentintegrations.llm.chat")
_chat.LlmChat = _LlmChat
_chat.UserMessage = _UserMessage
sys.modules.update({
    "emergentintegrations": _pkg,
    "emergentintegrations.llm": _llm,
    "emergentintegrations.llm.chat": _chat,
})

import fakeredis  # noqa: E402
import motor.motor_asyncio  # noqa: E402
from mongomock_motor import AsyncMongoMockClient  # noqa: E402

motor.motor_asyncio.AsyncIOMotorClient = AsyncMongoMockClient

import server  # noqa: E402
from memory_system import MemorySystem  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture
def llm():
    fake_llm.reset()
    return fake_llm


@pytest.fixture
def client(llm):
    """A TestClient on a completely fresh database and memory store."""
    server.client = AsyncMongoMockClient()
    server.db = server.client[os.environ["DB_NAME"]]
    server.memory_system = MemorySystem(redis_client=fakeredis.FakeRedis(decode_responses=True))
    with TestClient(server.app) as c:
        yield c


@pytest.fixture
def memory():
    return MemorySystem(redis_client=fakeredis.FakeRedis(decode_responses=True))


def register(client, email="dev@example.com", password="secret123"):
    res = client.post("/api/auth/register", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['token']}"}


@pytest.fixture
def auth(client):
    """Authorization headers for a freshly registered dashboard user."""
    return register(client)


@pytest.fixture
def api_key(client, auth):
    """X-API-Key headers for a plain dashboard key."""
    res = client.post("/api/dashboard/api-keys", json={"name": "test"}, headers=auth)
    assert res.status_code == 200, res.text
    return {"X-API-Key": res.json()["key"]}
