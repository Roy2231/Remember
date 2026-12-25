import os
import re
import json
import uuid
import math
import asyncio
import logging
from datetime import datetime, timezone

import llm
from memory_store import MemoryStore, StoreError
from workspace import WorkspaceStore

logger = logging.getLogger(__name__)

DEFAULT_THRESHOLD = 0.42
DEFAULT_WEIGHTS = {
    "relevance_weight": 0.40,
    "recency_weight": 0.25,
    "frequency_weight": 0.20,
    "feedback_weight": 0.15,
}

# How many relevance-scoring LLM calls may run at the same time.
SCORER_CONCURRENCY = 5
MAX_MEMORY_LENGTH = 2000
RECENCY_DECAY = 0.95

_WORD_RE = re.compile(r"[a-z0-9']+")


class MemoryStoreUnavailable(Exception):
    """Raised when a memory could not be written to the local store."""


def _tokenize(text):
    return set(_WORD_RE.findall(text.lower()))


def _parse_llm_json(raw):
    """Parse JSON from an LLM reply, tolerating code fences and surrounding prose."""
    cleaned = (raw or "").strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"(\{.*\}|\[.*\])", cleaned, re.DOTALL)
        if not match:
            raise
        return json.loads(match.group(1))


def _clamp01(value, default=0.5):
    try:
        return min(max(float(value), 0.0), 1.0)
    except (TypeError, ValueError):
        return default


class MemorySystem:
    def __init__(self, store=None):
        """``store`` defaults to the local SQLite file named by DATABASE_PATH."""
        if store is None:
            default_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "remember.db")
            store = MemoryStore(os.environ.get("DATABASE_PATH") or default_path)
        # Every key is kept apart per workspace (see workspace.py).
        self.store = WorkspaceStore(store)

    # ── LLM helpers ────────────────────────────────────────────────

    async def _complete(self, purpose, system, prompt, model=None):
        """Single seam for every LLM call; routed through the pluggable ``llm`` layer."""
        return await llm.complete(system=system, prompt=prompt, model=model, purpose=purpose)

    # ── Low-level reads ────────────────────────────────────────────

    def _fetch_many(self, memory_ids):
        """Fetch many memory records in one transaction. Returns [(id, data)]."""
        ids = list(memory_ids)
        if not ids:
            return []
        pipe = self.store.pipeline()
        for mid in ids:
            pipe.hgetall(f'memory:{mid}')
        return [(mid, data) for mid, data in zip(ids, pipe.execute()) if data]

    def _scope_ids(self, user_id=None, agent_id=None, session_id=None):
        """IDs of the memories visible in a scope.

        With a user_id the scope is that user's memories (narrowed to one agent if
        given). Without one it falls back to the agent, the session, or everything.
        """
        r = self.store
        if user_id:
            return r.smembers(f'user:{user_id}:memories')
        if agent_id:
            return r.smembers(f'agent:{agent_id}:memories')
        if session_id:
            return r.smembers(f'session:{session_id}:memories')
        return r.smembers('memories')

    def _load_scope(self, user_id=None, agent_id=None, session_id=None, playground_only=False):
        """Raw (id, data) pairs for a scope, with agent / playground narrowing applied."""
        rows = self._fetch_many(self._scope_ids(user_id, agent_id, session_id))
        if user_id and agent_id:
            rows = [(mid, d) for mid, d in rows if d.get('agent_id', '') == agent_id]
        if playground_only:
            # Playground memories are the ones not owned by an API user.
            rows = [(mid, d) for mid, d in rows if not d.get('user_id')]
        return rows

    def _parse_memory(self, mid, data):
        return {
            'id': mid,
            'text': data.get('text', ''),
            'user_id': data.get('user_id', ''),
            'agent_id': data.get('agent_id', ''),
            'session_id': data.get('session_id', ''),
            'relevance': float(data.get('relevance', 0)),
            'recency': float(data.get('recency', 0.5)),
            'frequency': float(data.get('frequency', 0.1)),
            'feedback': float(data.get('feedback', 0.5)),
            'final_score': float(data.get('final_score', 0)),
            'usage_count': int(data.get('usage_count', 0)),
            'active': data.get('active', 'true') == 'true',
            'created_at': data.get('created_at', '')
        }

    def _list(self, **scope):
        try:
            rows = self._load_scope(**scope)
        except StoreError as e:
            logger.warning(f"Memory store read failed: {e}")
            return []
        memories = [self._parse_memory(mid, data) for mid, data in rows]
        memories.sort(key=lambda m: m['created_at'], reverse=True)
        return memories

    # ── Pipeline stages ────────────────────────────────────────────

    async def retrieve_memories(self, query, limit=10, user_id=None, agent_id=None, playground_only=False):
        """Simulated vector retrieval: rank the scope's active memories by keyword overlap.

        Always pass a scope. A V1 caller must pass user_id so one end user can never
        be served another user's memories; the playground passes playground_only.
        """
        try:
            rows = self._load_scope(user_id=user_id, agent_id=agent_id, playground_only=playground_only)
        except StoreError as e:
            logger.warning(f"Memory store read failed: {e}")
            return []

        query_words = _tokenize(query)
        memories = []
        for mid, data in rows:
            if data.get('active', 'true') != 'true':
                continue
            mem_words = _tokenize(data.get('text', ''))
            overlap = len(query_words & mem_words)
            total = max(len(query_words | mem_words), 1)
            mem = self._parse_memory(mid, data)
            mem['similarity'] = round(overlap / total, 4)
            # A memory that has never been scored starts at a neutral relevance.
            mem['relevance'] = float(data.get('relevance', 0.5))
            memories.append(mem)

        # Most similar first; newer memories win ties.
        memories.sort(key=lambda m: (m['similarity'], m['created_at']), reverse=True)
        return memories[:limit]

    async def _score_one(self, query, mem, model, semaphore):
        async with semaphore:
            try:
                resp = await self._complete(
                    "scorer",
                    "You are a relevance scorer. Given a user query and a memory, rate the relevance from 0.0 to 1.0. Respond with ONLY a valid JSON object like: {\"score\": 0.75, \"reason\": \"brief reason\"}",
                    f"Query: \"{query}\"\nMemory: \"{mem['text']}\"\n\nRate relevance:",
                    model=model)
                result = _parse_llm_json(resp)
                mem['relevance'] = _clamp01(result.get('score', 0.5))
                mem['relevance_reason'] = str(result.get('reason', ''))
            except Exception as e:
                logger.warning(f"Relevance scoring failed for memory {mem['id']}: {e}")
                mem['relevance'] = _clamp01(mem.get('relevance', 0.5))
                mem['relevance_reason'] = 'Scoring unavailable'
        return mem

    async def score_relevance(self, query, memories, model=None):
        """Use the LLM to score each memory's relevance to the query (calls run concurrently)."""
        if not memories:
            return []
        semaphore = asyncio.Semaphore(SCORER_CONCURRENCY)
        return list(await asyncio.gather(*(self._score_one(query, m, model, semaphore) for m in memories)))

    def compute_final_score(self, mem, weights=None):
        w = {**DEFAULT_WEIGHTS, **(weights or {})}
        relevance = float(mem.get('relevance', 0))
        recency = float(mem.get('recency', 0.5))
        frequency = float(mem.get('frequency', 0.1))
        feedback = float(mem.get('feedback', 0.5))
        return round(
            relevance * w["relevance_weight"] + recency * w["recency_weight"]
            + frequency * w["frequency_weight"] + feedback * w["feedback_weight"], 4)

    async def filter_by_threshold(self, memories, threshold=DEFAULT_THRESHOLD, weights=None):
        passed = []
        filtered_out = []
        for mem in memories:
            final = self.compute_final_score(mem, weights)
            mem['final_score'] = final
            if final >= threshold:
                passed.append(mem)
            else:
                filtered_out.append(mem)
        passed.sort(key=lambda m: m['final_score'], reverse=True)
        return passed, filtered_out

    def persist_scores(self, memories):
        """Write relevance / final_score computed during a chat back to the store (best effort)."""
        if not memories:
            return
        try:
            pipe = self.store.pipeline()
            for mem in memories:
                fields = {'relevance': str(round(mem.get('relevance', 0.5), 4))}
                if 'final_score' in mem:
                    fields['final_score'] = str(round(mem['final_score'], 4))
                pipe.hset(f'memory:{mem["id"]}', mapping=fields)
            pipe.execute()
        except StoreError as e:
            logger.warning(f"Could not persist scores: {e}")

    async def generate_response(self, query, memories, chat_history=None, model=None):
        sections = [
            "You are a helpful AI assistant with memory capabilities. You remember past "
            "interactions and use them to provide personalized responses."
        ]
        if memories:
            sections.append("Relevant memories about this user:\n" + "\n".join(f"- {m['text']}" for m in memories))
        if chat_history:
            turns = []
            for h in chat_history:
                turns.append(f"User: {h.get('message', '')}")
                turns.append(f"Assistant: {h.get('response', '')}")
            sections.append("Earlier in this conversation:\n" + "\n".join(turns))
        sections.append(
            "Use these memories naturally in your response when relevant. Don't explicitly "
            "mention 'memories' unless asked. Keep responses concise and helpful."
        )

        return await self._complete("chat", "\n\n".join(sections), query, model=model)

    async def extract_memories(self, query, response, model=None):
        try:
            resp = await self._complete(
                "extractor",
                "You are an expert memory extraction system. Analyze conversations and extract key facts, preferences, goals, relationships, and important context that should be remembered for future interactions. Return ONLY a JSON array of strings. Each string is a distinct, specific memory. If nothing worth remembering, return []. Be thorough — capture nuanced preferences and implicit information.",
                f"User: {query}\nAssistant: {response}\n\nExtract all memorable facts as JSON array:",
                model=model or llm.default_extractor_model())
            result = _parse_llm_json(resp)
            if isinstance(result, list):
                return [m.strip() for m in result if isinstance(m, str) and m.strip()]
        except Exception as e:
            logger.warning(f"Memory extraction failed: {e}")
        return []

    # ── Writes ─────────────────────────────────────────────────────

    async def store_memories(self, memory_texts, user_id=None, agent_id=None, session_id=None):
        """Store new memories. Exact duplicates already in the same scope are skipped."""
        texts = []
        seen = set()
        for text in memory_texts:
            if not isinstance(text, str):
                continue
            text = text.strip()[:MAX_MEMORY_LENGTH]
            if text and text.lower() not in seen:
                seen.add(text.lower())
                texts.append(text)
        if not texts:
            return []
        try:
            scope = {'user_id': user_id, 'agent_id': agent_id, 'session_id': session_id}
            if any(scope.values()):
                existing = {d.get('text', '').strip().lower() for _, d in self._load_scope(**scope)}
                texts = [t for t in texts if t.lower() not in existing]

            stored = []
            now = datetime.now(timezone.utc).isoformat()
            pipe = self.store.pipeline()
            for text in texts:
                mid = str(uuid.uuid4())
                mapping = {
                    'text': text,
                    'relevance': '0.5',
                    'recency': '1.0',
                    'frequency': '0.1',
                    'feedback': '0.5',
                    'final_score': '0.5',
                    'usage_count': '0',
                    'active': 'true',
                    'created_at': now,
                }
                if user_id:
                    mapping['user_id'] = user_id
                if agent_id:
                    mapping['agent_id'] = agent_id
                if session_id:
                    mapping['session_id'] = session_id
                pipe.hset(f'memory:{mid}', mapping=mapping)
                pipe.sadd('memories', mid)
                if user_id:
                    pipe.sadd(f'user:{user_id}:memories', mid)
                if agent_id:
                    pipe.sadd(f'agent:{agent_id}:memories', mid)
                if session_id:
                    pipe.sadd(f'session:{session_id}:memories', mid)
                stored.append({'id': mid, 'text': text})
            pipe.execute()
            return stored
        except StoreError as e:
            raise MemoryStoreUnavailable(f"Memory store error: {e}") from e

    # ── Queries ────────────────────────────────────────────────────

    def get_all_memories(self, agent_id=None, playground_only=False):
        return self._list(agent_id=agent_id, playground_only=playground_only)

    def get_memories_for_user(self, user_id, agent_id=None):
        return self._list(user_id=user_id, agent_id=agent_id)

    def get_memories_for_agent(self, agent_id):
        return self._list(agent_id=agent_id)

    def get_memories_for_session(self, session_id):
        return self._list(session_id=session_id)

    def get_memory(self, memory_id):
        try:
            data = self.store.hgetall(f'memory:{memory_id}')
        except StoreError:
            return None
        return self._parse_memory(memory_id, data) if data else None

    def count_memories(self):
        try:
            return self.store.scard('memories')
        except StoreError:
            return 0

    def count_memories_for_users(self, user_ids):
        """{user_id: memory count} for many users in one round trip."""
        user_ids = list(user_ids)
        if not user_ids:
            return {uid: 0 for uid in user_ids}
        try:
            pipe = self.store.pipeline()
            for uid in user_ids:
                pipe.scard(f'user:{uid}:memories')
            return dict(zip(user_ids, pipe.execute()))
        except StoreError:
            return {uid: 0 for uid in user_ids}

    # ── Mutations ──────────────────────────────────────────────────

    def delete_memory(self, memory_id):
        """Delete a memory and every index entry pointing at it. Returns False if it did not exist."""
        try:
            data = self.store.hgetall(f'memory:{memory_id}')
            pipe = self.store.pipeline()
            pipe.delete(f'memory:{memory_id}')
            pipe.srem('memories', memory_id)
            for field, prefix in (('user_id', 'user'), ('agent_id', 'agent'), ('session_id', 'session')):
                if data.get(field):
                    pipe.srem(f'{prefix}:{data[field]}:memories', memory_id)
            pipe.execute()
            return bool(data)
        except StoreError as e:
            logger.warning(f"Could not delete memory {memory_id}: {e}")
            return False

    def toggle_memory(self, memory_id):
        """Flip a memory's active flag. Returns the new state, or None if it does not exist."""
        try:
            current = self.store.hget(f'memory:{memory_id}', 'active')
            if current is None:
                return None
            new_val = 'false' if current == 'true' else 'true'
            self.store.hset(f'memory:{memory_id}', 'active', new_val)
            return new_val == 'true'
        except StoreError as e:
            logger.warning(f"Could not toggle memory {memory_id}: {e}")
            return None

    def update_feedback(self, memory_id, feedback_score, weights=None):
        """Set a memory's feedback score and refresh its final score. Returns False if missing."""
        feedback_score = _clamp01(feedback_score)
        try:
            data = self.store.hgetall(f'memory:{memory_id}')
            if not data:
                return False
            final = self.compute_final_score({
                'relevance': float(data.get('relevance', 0)),
                'recency': float(data.get('recency', 0.5)),
                'frequency': float(data.get('frequency', 0.1)),
                'feedback': feedback_score,
            }, weights)
            self.store.hset(f'memory:{memory_id}', mapping={
                'feedback': str(feedback_score), 'final_score': str(final),
            })
            return True
        except StoreError as e:
            logger.warning(f"Could not update feedback for {memory_id}: {e}")
            return False

    def update_memory_usage(self, memory_ids, user_id=None, agent_id=None, playground_only=False):
        """Bump usage for the memories that were used and decay recency for the rest of the scope.

        Decay is limited to the same scope retrieval used, so one user's chat never
        ages another user's memories.
        """
        used = set(memory_ids)
        if not used:
            return
        try:
            r = self.store
            pipe = r.pipeline()
            for mid in used:
                pipe.hincrby(f'memory:{mid}', 'usage_count', 1)
            counts = dict(zip(used, pipe.execute()))

            pipe = r.pipeline()
            for mid, usage in counts.items():
                freq_score = min(math.log(int(usage) + 1) / 5, 1.0)
                pipe.hset(f'memory:{mid}', mapping={'frequency': str(round(freq_score, 3)), 'recency': '1.0'})
            for mid, data in self._load_scope(user_id=user_id, agent_id=agent_id, playground_only=playground_only):
                if mid in used:
                    continue
                current = float(data.get('recency') or 0.5)
                pipe.hset(f'memory:{mid}', 'recency', str(round(max(current * RECENCY_DECAY, 0.01), 3)))
            pipe.execute()
        except StoreError as e:
            logger.warning(f"Could not update memory usage: {e}")
