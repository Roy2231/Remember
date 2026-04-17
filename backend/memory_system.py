import os
import json
import time
import socket
import uuid
import math
import redis
import logging
from datetime import datetime, timezone
from emergentintegrations.llm.chat import LlmChat, UserMessage

logger = logging.getLogger(__name__)

AVAILABLE_MODELS = {
    "gpt-4o-mini": {"provider": "openai", "model": "gpt-4o-mini", "label": "GPT-4o Mini"},
    "gpt-4o": {"provider": "openai", "model": "gpt-4o", "label": "GPT-4o"},
    "gpt-5.2": {"provider": "openai", "model": "gpt-5.2", "label": "GPT-5.2"},
    "claude-sonnet-4.5": {"provider": "anthropic", "model": "claude-sonnet-4-5-20250929", "label": "Claude Sonnet 4.5"},
    "claude-sonnet-4": {"provider": "anthropic", "model": "claude-4-sonnet-20250514", "label": "Claude Sonnet 4"},
    "gemini-3-flash": {"provider": "gemini", "model": "gemini-3-flash-preview", "label": "Gemini 3 Flash"},
}

DEFAULT_MODEL = "gpt-4o-mini"


class MemorySystem:
    def __init__(self):
        self.redis_client = redis.Redis(host='localhost', port=6379, decode_responses=True, socket_connect_timeout=0.3, socket_timeout=0.3, retry_on_timeout=False)
        self.api_key = os.environ.get('EMERGENT_LLM_KEY')
        # Cache redis health for short intervals to avoid per-call latency when redis is down
        self._redis_health_cache = {"ok": None, "checked_at": 0.0}
        self._redis_health_ttl = 15.0  # seconds

    def _make_chat(self, session_prefix, system_message, model=None):
        """Create LlmChat with the specified model or default."""
        model_key = model or DEFAULT_MODEL
        model_cfg = AVAILABLE_MODELS.get(model_key, AVAILABLE_MODELS[DEFAULT_MODEL])
        chat = LlmChat(
            api_key=self.api_key,
            session_id=f"{session_prefix}-{uuid.uuid4()}",
            system_message=system_message
        ).with_model(model_cfg["provider"], model_cfg["model"])
        return chat

    def _redis_ok(self):
        now = time.monotonic()
        cache = self._redis_health_cache
        # Use cached result if still fresh
        if cache["ok"] is not None and (now - cache["checked_at"]) < self._redis_health_ttl:
            return cache["ok"]
        # Use raw socket with strict timeout — redis-py's socket_connect_timeout
        # is unreliable in containerized envs when the kernel returns EADDRNOTAVAIL.
        ok = False
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(0.2)
            result = s.connect_ex(('127.0.0.1', 6379))
            s.close()
            ok = (result == 0)
        except Exception:
            ok = False
        cache["ok"] = ok
        cache["checked_at"] = now
        # If redis is down, extend TTL so we don't keep retrying
        self._redis_health_ttl = 15.0 if ok else 30.0
        return ok

    def _invalidate_redis_health(self):
        self._redis_health_cache = {"ok": None, "checked_at": 0.0}

    async def retrieve_memories(self, query, limit=10):
        """Simulate Pinecone retrieval using keyword overlap similarity"""
        if not self._redis_ok():
            return []
        try:
            all_ids = self.redis_client.smembers('memories')
        except Exception:
            return []
        memories = []
        query_words = set(query.lower().split())

        for mid in all_ids:
            data = self.redis_client.hgetall(f'memory:{mid}')
            if not data or data.get('active', 'true') != 'true':
                continue
            mem_words = set(data.get('text', '').lower().split())
            overlap = len(query_words & mem_words)
            total = max(len(query_words | mem_words), 1)
            similarity = overlap / total
            memories.append({
                'id': mid,
                'text': data.get('text', ''),
                'similarity': round(similarity, 4),
                'relevance': float(data.get('relevance', 0.5)),
                'recency': float(data.get('recency', 0.5)),
                'frequency': float(data.get('frequency', 0.1)),
                'feedback': float(data.get('feedback', 0.5)),
                'usage_count': int(data.get('usage_count', 0)),
                'created_at': data.get('created_at', ''),
            })

        memories.sort(key=lambda m: m['similarity'], reverse=True)
        return memories[:limit]

    async def score_relevance(self, query, memories, model=None):
        """Use LLM to score relevance of each memory to the query"""
        if not memories:
            return []

        scored = []
        for mem in memories:
            try:
                scorer = self._make_chat("scorer",
                    "You are a relevance scorer. Given a user query and a memory, rate the relevance from 0.0 to 1.0. Respond with ONLY a valid JSON object like: {\"score\": 0.75, \"reason\": \"brief reason\"}",
                    model=model)

                resp = await scorer.send_message(
                    UserMessage(text=f"Query: \"{query}\"\nMemory: \"{mem['text']}\"\n\nRate relevance:")
                )
                # Try to parse JSON from response
                cleaned = resp.strip()
                if cleaned.startswith("```"):
                    cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
                result = json.loads(cleaned)
                mem['relevance'] = min(max(float(result.get('score', 0.5)), 0), 1)
                mem['relevance_reason'] = result.get('reason', '')
            except Exception as e:
                logger.warning(f"Relevance scoring failed for memory {mem['id']}: {e}")
                mem['relevance'] = float(mem.get('relevance', 0.5))
                mem['relevance_reason'] = 'Scoring unavailable'
            scored.append(mem)
        return scored

    def compute_final_score(self, mem):
        relevance = float(mem.get('relevance', 0))
        recency = float(mem.get('recency', 0.5))
        frequency = float(mem.get('frequency', 0.1))
        feedback = float(mem.get('feedback', 0.5))
        return round((relevance * 0.4) + (recency * 0.25) + (frequency * 0.2) + (feedback * 0.15), 4)

    async def filter_by_threshold(self, memories, threshold=0.42):
        passed = []
        filtered_out = []
        for mem in memories:
            final = self.compute_final_score(mem)
            mem['final_score'] = final
            if final >= threshold:
                passed.append(mem)
            else:
                filtered_out.append(mem)
        return passed, filtered_out

    async def generate_response(self, query, memories, chat_history=None, model=None):
        context = ""
        if memories:
            context = "Relevant memories about this user:\n"
            for mem in memories:
                context += f"- {mem['text']}\n"

        system_msg = f"""You are a helpful AI assistant with memory capabilities. You remember past interactions and use them to provide personalized responses.

{context}

Use these memories naturally in your response when relevant. Don't explicitly mention 'memories' unless asked. Keep responses concise and helpful."""

        chat = self._make_chat("chat", system_msg, model=model)

        response = await chat.send_message(UserMessage(text=query))
        return response

    async def extract_memories(self, query, response, model=None):
        try:
            extractor = self._make_chat("extractor",
                "You are an expert memory extraction system. Analyze conversations and extract key facts, preferences, goals, relationships, and important context that should be remembered for future interactions. Return ONLY a JSON array of strings. Each string is a distinct, specific memory. If nothing worth remembering, return []. Be thorough — capture nuanced preferences and implicit information.",
                model=model or "claude-sonnet-4.5")

            resp = await extractor.send_message(
                UserMessage(text=f"User: {query}\nAssistant: {response}\n\nExtract all memorable facts as JSON array:")
            )
            cleaned = resp.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
            result = json.loads(cleaned)
            if isinstance(result, list):
                return [m for m in result if isinstance(m, str) and m.strip()]
        except Exception as e:
            logger.warning(f"Memory extraction failed: {e}")
        return []

    async def store_memories(self, memory_texts, user_id=None, agent_id=None, session_id=None):
        stored = []
        for text in memory_texts:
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
                'created_at': datetime.now(timezone.utc).isoformat()
            }
            if user_id:
                mapping['user_id'] = user_id
            if agent_id:
                mapping['agent_id'] = agent_id
            if session_id:
                mapping['session_id'] = session_id
            self.redis_client.hset(f'memory:{mid}', mapping=mapping)
            self.redis_client.sadd('memories', mid)
            if user_id:
                self.redis_client.sadd(f'user:{user_id}:memories', mid)
            if agent_id:
                self.redis_client.sadd(f'agent:{agent_id}:memories', mid)
            if session_id:
                self.redis_client.sadd(f'session:{session_id}:memories', mid)
            stored.append({'id': mid, 'text': text})
        return stored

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

    def get_all_memories(self, agent_id=None):
        if not self._redis_ok():
            return []
        try:
            if agent_id:
                all_ids = self.redis_client.smembers(f'agent:{agent_id}:memories')
            else:
                all_ids = self.redis_client.smembers('memories')
        except Exception:
            return []
        memories = []
        for mid in all_ids:
            data = self.redis_client.hgetall(f'memory:{mid}')
            if not data:
                continue
            memories.append(self._parse_memory(mid, data))
        memories.sort(key=lambda m: m['created_at'], reverse=True)
        return memories

    def get_memories_for_user(self, user_id, agent_id=None):
        if not self._redis_ok():
            return []
        try:
            mem_ids = self.redis_client.smembers(f'user:{user_id}:memories')
        except Exception:
            return []
        memories = []
        for mid in mem_ids:
            data = self.redis_client.hgetall(f'memory:{mid}')
            if data:
                if agent_id and data.get('agent_id', '') != agent_id:
                    continue
                memories.append(self._parse_memory(mid, data))
        memories.sort(key=lambda m: m['created_at'], reverse=True)
        return memories

    def get_memories_for_agent(self, agent_id):
        if not self._redis_ok():
            return []
        try:
            mem_ids = self.redis_client.smembers(f'agent:{agent_id}:memories')
        except Exception:
            return []
        memories = []
        for mid in mem_ids:
            data = self.redis_client.hgetall(f'memory:{mid}')
            if data:
                memories.append(self._parse_memory(mid, data))
        memories.sort(key=lambda m: m['created_at'], reverse=True)
        return memories

    def get_memories_for_session(self, session_id):
        if not self._redis_ok():
            return []
        try:
            mem_ids = self.redis_client.smembers(f'session:{session_id}:memories')
        except Exception:
            return []
        memories = []
        for mid in mem_ids:
            data = self.redis_client.hgetall(f'memory:{mid}')
            if data:
                memories.append(self._parse_memory(mid, data))
        memories.sort(key=lambda m: m['created_at'], reverse=True)
        return memories

    def get_all_user_ids(self):
        if not self._redis_ok():
            return []
        try:
            all_ids = self.redis_client.smembers('memories')
            user_ids = set()
            for mid in all_ids:
                uid = self.redis_client.hget(f'memory:{mid}', 'user_id')
                if uid:
                    user_ids.add(uid)
            return list(user_ids)
        except Exception:
            return []

    def delete_memory(self, memory_id):
        try:
            self.redis_client.delete(f'memory:{memory_id}')
            self.redis_client.srem('memories', memory_id)
        except Exception:
            pass

    def toggle_memory(self, memory_id):
        try:
            current = self.redis_client.hget(f'memory:{memory_id}', 'active')
            new_val = 'false' if current == 'true' else 'true'
            self.redis_client.hset(f'memory:{memory_id}', 'active', new_val)
            return new_val == 'true'
        except Exception:
            return True

    def update_feedback(self, memory_id, feedback_score):
        try:
            self.redis_client.hset(f'memory:{memory_id}', 'feedback', str(feedback_score))
            data = self.redis_client.hgetall(f'memory:{memory_id}')
            if data:
                final = self.compute_final_score({
                    'relevance': float(data.get('relevance', 0)),
                    'recency': float(data.get('recency', 0.5)),
                    'frequency': float(data.get('frequency', 0.1)),
                    'feedback': feedback_score
                })
                self.redis_client.hset(f'memory:{memory_id}', 'final_score', str(final))
        except Exception:
            pass

    def update_memory_usage(self, memory_ids):
        try:
            for mid in memory_ids:
                self.redis_client.hincrby(f'memory:{mid}', 'usage_count', 1)
                usage = int(self.redis_client.hget(f'memory:{mid}', 'usage_count') or 0)
                freq_score = min(math.log(usage + 1) / 5, 1.0)
                self.redis_client.hset(f'memory:{mid}', 'frequency', str(round(freq_score, 3)))
                self.redis_client.hset(f'memory:{mid}', 'recency', '1.0')

            all_ids = self.redis_client.smembers('memories')
            used_set = set(memory_ids)
            for mid in all_ids:
                if mid not in used_set:
                    current = float(self.redis_client.hget(f'memory:{mid}', 'recency') or 0.5)
                    new_recency = max(current * 0.95, 0.01)
                    self.redis_client.hset(f'memory:{mid}', 'recency', str(round(new_recency, 3)))
        except Exception:
            pass
