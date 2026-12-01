"""Run Remember with no services at all, to try it out or work on the frontend.

    pip install -r requirements-dev.txt
    python demo.py            # API on http://localhost:8001

MongoDB and Redis are replaced by in-memory stand-ins, so everything vanishes
when the process stops. If no LLM is configured, a canned one answers so the
whole pipeline still runs. Sign in with demo@example.com / demo-password.

Never use this for real data.
"""
import json
import os
import re

os.environ.setdefault("MONGO_URL", "mongodb://in-memory")
os.environ.setdefault("DB_NAME", "remember_demo")
os.environ.setdefault("JWT_SECRET", "demo-only-secret-do-not-use-in-production")
os.environ.setdefault("ADMIN_EMAIL", "demo@example.com")
os.environ.setdefault("ADMIN_PASSWORD", "demo-password")

import fakeredis  # noqa: E402
import motor.motor_asyncio  # noqa: E402
from mongomock_motor import AsyncMongoMockClient  # noqa: E402

motor.motor_asyncio.AsyncIOMotorClient = AsyncMongoMockClient

import llm  # noqa: E402
import server  # noqa: E402
from memory_system import MemorySystem  # noqa: E402

_WORDS = re.compile(r"[a-z0-9']+")
_STOP = {"the", "a", "an", "is", "are", "i", "my", "to", "of", "and", "what", "do", "you", "in", "for", "me", "it"}


def _words(text):
    return {w for w in _WORDS.findall(text.lower()) if w not in _STOP}


class DemoProvider(llm.LLMProvider):
    """A canned stand-in LLM: scores by word overlap and 'extracts' first-person sentences."""

    name = "demo"

    def models(self):
        return [{"model": "canned", "label": "Demo (canned replies)"}]

    async def complete(self, *, model, system, prompt, purpose="chat"):
        if purpose == "scorer":
            query, _, memory = prompt.partition("\nMemory:")
            q, m = _words(query), _words(memory)
            overlap = len(q & m) / max(len(q), 1)
            return json.dumps({"score": round(min(0.25 + overlap * 1.5, 1.0), 2),
                               "reason": "shared words" if overlap else "no overlap"})
        if purpose == "extractor":
            user_turn = prompt.split("\nAssistant:")[0].removeprefix("User: ")
            facts = [s.strip() for s in re.split(r"[.!?\n]", user_turn)
                     if re.match(r"\s*(i |i'm |my |we )", s, re.I) and len(s.split()) >= 3]
            return json.dumps([re.sub(r"^(?i:i am|i'm) ", "User is ", re.sub(r"^(?i:my) ", "User's ", f)) for f in facts])
        known = re.findall(r"^- (.+)$", system, re.M)
        if known:
            return "Here's what I remember that seems relevant: " + "; ".join(known) + "."
        return "This is the demo LLM, so replies are canned. Tell me something about yourself and ask about it later."


if not llm.available_models():
    llm.register_provider(DemoProvider())
    print("No LLM configured: using the canned demo LLM.")

server.memory_system = MemorySystem(redis_client=fakeredis.FakeRedis(decode_responses=True))

if __name__ == "__main__":
    import uvicorn
    print("Sign in with demo@example.com / demo-password")
    uvicorn.run(server.app, host="127.0.0.1", port=int(os.environ.get("PORT", "8001")))
