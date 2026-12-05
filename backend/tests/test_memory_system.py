import asyncio

import pytest
import sqlite3

from memory_system import MemoryStoreUnavailable, MemorySystem, _parse_llm_json


def run(coro):
    return asyncio.run(coro)


def test_parse_llm_json_tolerates_fences_and_prose():
    assert _parse_llm_json('{"score": 0.5}') == {"score": 0.5}
    assert _parse_llm_json('```json\n["a", "b"]\n```') == ["a", "b"]
    assert _parse_llm_json('Sure! Here it is: {"score": 0.7, "reason": "x"} Hope that helps') == {"score": 0.7, "reason": "x"}
    with pytest.raises(ValueError):
        _parse_llm_json("no json here")


def test_store_cleans_and_deduplicates(memory):
    stored = run(memory.store_memories(["  Likes tea ", "likes tea", "", None, "Likes coffee"], user_id="u"))
    assert [s["text"] for s in stored] == ["Likes tea", "Likes coffee"]
    # Storing the same fact again for the same user is a no-op...
    assert run(memory.store_memories(["LIKES TEA"], user_id="u")) == []
    # ...but another user can have the same fact.
    assert len(run(memory.store_memories(["Likes tea"], user_id="other"))) == 1
    assert len(memory.get_memories_for_user("u")) == 2


def test_retrieval_is_scoped_and_ranked(memory):
    run(memory.store_memories(["Loves hiking in the mountains", "Works at Acme"], user_id="u1"))
    run(memory.store_memories(["Loves hiking too"], user_id="u2"))
    run(memory.store_memories(["Playground note about hiking"], session_id="s1"))

    u1 = run(memory.retrieve_memories("hiking mountains?", user_id="u1"))
    assert [m["text"] for m in u1] == ["Loves hiking in the mountains", "Works at Acme"]
    assert u1[0]["similarity"] > u1[1]["similarity"] == 0

    playground = run(memory.retrieve_memories("hiking", playground_only=True))
    assert [m["text"] for m in playground] == ["Playground note about hiking"]

    assert len(run(memory.retrieve_memories("hiking", user_id="u1", limit=1))) == 1


def test_inactive_memories_are_not_retrieved(memory):
    mid = run(memory.store_memories(["Fact"], user_id="u"))[0]["id"]
    assert memory.toggle_memory(mid) is False
    assert run(memory.retrieve_memories("fact", user_id="u")) == []
    assert memory.toggle_memory(mid) is True
    assert memory.toggle_memory("missing") is None


def test_delete_removes_every_index_entry(memory):
    mid = run(memory.store_memories(["Fact"], user_id="u", agent_id="a"))[0]["id"]
    assert memory.delete_memory(mid) is True
    r = memory.store
    assert r.scard("memories") == r.scard("user:u:memories") == r.scard("agent:a:memories") == 0
    assert memory.delete_memory(mid) is False


def test_usage_update_only_decays_the_same_scope(memory):
    used, unused = [s["id"] for s in run(memory.store_memories(["Used fact", "Unused fact"], user_id="u1"))]
    other = run(memory.store_memories(["Other user's fact"], user_id="u2"))[0]["id"]

    memory.update_memory_usage([used], user_id="u1")

    assert memory.get_memory(used)["usage_count"] == 1
    assert memory.get_memory(used)["frequency"] > 0.1
    assert memory.get_memory(unused)["recency"] == 0.95
    assert memory.get_memory(other)["recency"] == 1.0


def test_final_score_weights(memory):
    mem = {"relevance": 1.0, "recency": 0.0, "frequency": 0.0, "feedback": 0.0}
    assert memory.compute_final_score(mem) == 0.4
    assert memory.compute_final_score(mem, {"relevance_weight": 0.5}) == 0.5


def test_feedback_recomputes_final_score(memory):
    mid = run(memory.store_memories(["Fact"], user_id="u"))[0]["id"]
    assert memory.update_feedback(mid, 1.0) is True
    mem = memory.get_memory(mid)
    assert mem["feedback"] == 1.0
    assert mem["final_score"] == memory.compute_final_score(mem)
    assert memory.update_feedback("missing", 1.0) is False


def test_scoring_runs_concurrently_and_survives_failures(memory, llm):
    in_flight = peak = 0

    calls = iter(range(100))

    async def slow_complete(purpose, system, prompt, model=None):
        nonlocal in_flight, peak
        # The first call fails, to prove a single bad reply does not sink the batch.
        fail = next(calls) == 0
        in_flight += 1
        peak = max(peak, in_flight)
        await asyncio.sleep(0.01)
        in_flight -= 1
        if fail:
            raise RuntimeError("LLM down")
        return '{"score": 0.8, "reason": "ok"}'

    mems = [{"id": str(i), "text": f"memory {i}", "relevance": 0.3} for i in range(8)]
    memory._complete = slow_complete

    scored = run(memory.score_relevance("query", mems))

    assert len(scored) == 8
    assert peak > 1, "relevance scoring should not be one-at-a-time"
    assert sorted(m["relevance"] for m in scored) == [0.3] + [0.8] * 7


def test_memories_survive_a_restart(tmp_path):
    from memory_store import MemoryStore
    path = tmp_path / "remember.db"
    first = MemorySystem(store=MemoryStore(path))
    mid = run(first.store_memories(["Prefers tea"], user_id="u"))[0]["id"]
    first.update_feedback(mid, 0.9)
    first.store.close()

    again = MemorySystem(store=MemoryStore(path))
    assert [m["text"] for m in again.get_memories_for_user("u")] == ["Prefers tea"]
    assert again.get_memory(mid)["feedback"] == 0.9
    assert again.count_memories() == 1


def test_pipeline_is_all_or_nothing():
    from memory_store import MemoryStore
    store = MemoryStore()
    pipe = store.pipeline()
    pipe.hset("memory:1", mapping={"text": "kept?"})
    pipe.hincrby("memory:1", "text")  # not a number, so this fails
    with pytest.raises(ValueError):
        pipe.execute()
    assert store.hgetall("memory:1") == {}


class _BrokenStore:
    """A store whose file can no longer be read or written."""

    def __getattr__(self, name):
        def fail(*args, **kwargs):
            raise sqlite3.OperationalError("disk I/O error")
        return fail


def test_broken_store_degrades_gracefully():
    memory = MemorySystem(store=_BrokenStore())
    assert memory.get_all_memories() == []
    assert memory.get_memories_for_user("u") == []
    assert memory.count_memories() == 0
    assert run(memory.retrieve_memories("q", user_id="u")) == []
    assert memory.delete_memory("x") is False
    memory.update_memory_usage(["x"], user_id="u")  # must not raise
    with pytest.raises(MemoryStoreUnavailable):
        run(memory.store_memories(["Fact"], user_id="u"))
