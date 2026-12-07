

def store(client, api_key, user_id, memories):
    res = client.post("/api/v1/memories", json={"user_id": user_id, "memories": memories}, headers=api_key)
    assert res.status_code == 200, res.text
    return res.json()


# ── V1 API ─────────────────────────────────────────────────────────

def test_v1_works_without_a_key_but_rejects_a_wrong_one(client):
    assert client.post("/api/v1/memories", json={"user_id": "u", "memories": ["x"]}).status_code == 200
    assert len(client.get("/api/v1/users/u/memories").json()) == 1
    bad = {"X-API-Key": "mk_live_nope"}
    assert client.post("/api/v1/chat", json={"user_id": "u", "message": "hi"}, headers=bad).status_code == 401


def test_revoked_key_stops_working(client, auth, api_key):
    key_id = client.get("/api/dashboard/api-keys", headers=auth).json()[0]["id"]
    assert client.delete(f"/api/dashboard/api-keys/{key_id}", headers=auth).status_code == 200
    assert client.post("/api/v1/memories", json={"user_id": "u", "memories": ["x"]}, headers=api_key).status_code == 401


def test_api_key_list_never_exposes_full_key(client, auth, api_key):
    listed = client.get("/api/dashboard/api-keys", headers=auth).json()
    assert listed and all("key" not in k for k in listed)
    assert api_key["X-API-Key"] not in str(listed)


def test_v1_chat_never_uses_another_users_memories(client, api_key, llm):
    """Regression: retrieval used to search every memory in the system."""
    store(client, api_key, "alice", ["Alice's bank PIN hint is her dog's name Rex"])
    store(client, api_key, "bob", ["Bob likes tea"])

    res = client.post("/api/v1/chat", json={"user_id": "bob", "message": "what is the bank PIN hint dog name"}, headers=api_key)
    assert res.status_code == 200, res.text
    used = [m["text"] for m in res.json()["used_memories"]]
    assert used == ["Bob likes tea"]
    # Nothing of Alice's was sent to the LLM at any stage.
    assert not any("Rex" in system or "Rex" in text for _, system, text in llm.calls)

    ctx = client.post("/api/v1/hook/context", json={"user_id": "bob", "message": "bank PIN dog"}, headers=api_key).json()
    assert "Rex" not in ctx["context"]
    assert ctx["memories_available"] == 1


def test_v1_chat_stores_extracted_memories_for_that_user(client, api_key, llm):
    llm.extracted = ["User is learning Rust"]
    res = client.post("/api/v1/chat", json={"user_id": "carol", "message": "I'm learning Rust"}, headers=api_key)
    assert res.json()["new_memories"] == 1
    mems = client.get("/api/v1/users/carol/memories", headers=api_key).json()
    assert [m["text"] for m in mems] == ["User is learning Rust"]
    assert client.get("/api/v1/users/dave/memories", headers=api_key).json() == []


def test_agent_keys_are_isolated_from_each_other(client, auth):
    def agent_key(name):
        res = client.post("/api/agents", json={"name": name, "category": "sales"}, headers=auth)
        assert res.status_code == 200, res.text
        return {"X-API-Key": res.json()["api_key"]}

    key_a, key_b = agent_key("A"), agent_key("B")
    store(client, key_a, "shared-user", ["Fact known to agent A"])
    assert len(client.get("/api/v1/users/shared-user/memories", headers=key_a).json()) == 1
    assert client.get("/api/v1/users/shared-user/memories", headers=key_b).json() == []


def test_agent_scoring_weights_are_applied(client, auth, llm):
    """An agent's category weights must change the final score (they used to be ignored)."""
    llm.relevance = 1.0
    scores = {}
    for category in ("research", "sales"):
        agent = client.post("/api/agents", json={"name": category, "category": category}, headers=auth).json()
        key = {"X-API-Key": agent["api_key"]}
        store(client, key, "u1", ["User studies protein folding"])
        res = client.post("/api/v1/chat", json={"user_id": "u1", "message": "protein folding"}, headers=key).json()
        scores[category] = res["used_memories"][0]["score"]
    # relevance=1, recency=1, frequency=0.1, feedback=0.5
    assert scores["research"] == round(0.50 + 0.15 + 0.02 + 0.075, 3)
    assert scores["sales"] == round(0.35 + 0.30 + 0.02 + 0.075, 3)


def test_agent_rejects_unknown_model_and_can_be_deleted(client, auth):
    assert client.post("/api/agents", json={"name": "x", "extractor_model": "nope"}, headers=auth).status_code == 400
    agent = client.post("/api/agents", json={"name": "mine"}, headers=auth).json()
    assert [a["id"] for a in client.get("/api/agents").json()] == [agent["id"]]
    assert client.delete(f"/api/agents/{agent['id']}").status_code == 200
    assert client.get(f"/api/agents/{agent['id']}").status_code == 404
    key = {"X-API-Key": agent["api_key"]}
    assert client.post("/api/v1/memories", json={"user_id": "u", "memories": ["x"]}, headers=key).status_code == 401


def test_dashboard_needs_no_sign_in(client):
    assert client.get("/api/dashboard/stats").status_code == 200
    assert client.get("/api/sessions").status_code == 200
    assert client.post("/api/auth/login", json={"email": "a@b.co", "password": "x"}).status_code == 404


def test_request_validation(client, api_key):
    assert client.post("/api/v1/chat", json={"user_id": "", "message": "hi"}, headers=api_key).status_code == 422
    assert client.post("/api/v1/chat", json={"user_id": "u", "message": ""}, headers=api_key).status_code == 422
    body = {"user_id": "u", "message": "hi", "max_memories": 100000}
    assert client.post("/api/v1/hook/context", json=body, headers=api_key).status_code == 422


# ── Playground ─────────────────────────────────────────────────────

def test_playground_chat_full_pipeline(client, auth, llm):
    llm.extracted = ["User's favourite colour is teal"]
    first = client.post("/api/chat", json={"message": "My favourite colour is teal", "session_id": "s1"}, headers=auth)
    assert first.status_code == 200, first.text
    assert first.json()["used_memories"] == []

    llm.extracted = []
    second = client.post("/api/chat", json={"message": "what is my favourite colour", "session_id": "s1"}, headers=auth).json()
    assert [m["text"] for m in second["used_memories"]] == ["User's favourite colour is teal"]

    # The reply prompt carries both the memory and the earlier turn of this session.
    system_prompt = [system for kind, system, _ in llm.calls if kind == "chat"][-1]
    assert "favourite colour is teal" in system_prompt
    assert "User: My favourite colour is teal" in system_prompt

    trace = client.get(f"/api/execution/{second['execution_id']}", headers=auth).json()
    assert [n["id"] for n in trace["nodes"]] == [
        "user_input", "memory_retrieval", "relevance_scorer", "threshold_filter",
        "final_response", "memory_extraction", "memory_storage"]

    sessions = client.get("/api/sessions", headers=auth).json()
    assert sessions[0]["id"] == "s1" and sessions[0]["message_count"] == 2
    assert len(client.get("/api/chat/history", params={"session_id": "s1"}, headers=auth).json()) == 2

    mems = client.get("/api/memories", params={"session_id": "s1"}, headers=auth).json()
    assert len(mems) == 1 and mems[0]["usage_count"] == 1 and mems[0]["relevance"] == 0.9


def test_playground_does_not_see_api_user_memories(client, auth, api_key):
    store(client, api_key, "alice", ["Alice secret project is Falcon"])
    res = client.post("/api/chat", json={"message": "secret project Falcon"}, headers=auth).json()
    assert res["used_memories"] == [] and res["discarded_memories"] == []


def test_low_relevance_memories_are_filtered(client, auth, llm):
    llm.extracted = ["User owns a guitar"]
    client.post("/api/chat", json={"message": "I own a guitar", "session_id": "s"}, headers=auth)
    llm.extracted, llm.relevance = [], 0.0
    res = client.post("/api/chat", json={"message": "deploy to AWS", "session_id": "s"}, headers=auth).json()
    assert res["used_memories"] == []
    assert [m["text"] for m in res["discarded_memories"]] == ["User owns a guitar"]


def test_memory_mutations(client, auth, llm):
    llm.extracted = ["User has a cat"]
    client.post("/api/chat", json={"message": "I have a cat", "session_id": "s"}, headers=auth)
    mid = client.get("/api/memories", headers=auth).json()[0]["id"]

    assert client.post(f"/api/memories/{mid}/feedback", json={"score": 1.0}, headers=auth).status_code == 200
    assert client.post(f"/api/memories/{mid}/feedback", json={"score": 5}, headers=auth).status_code == 422
    assert client.get("/api/memories", headers=auth).json()[0]["feedback"] == 1.0

    assert client.patch(f"/api/memories/{mid}/toggle", headers=auth).json() == {"id": mid, "active": False}
    assert client.delete(f"/api/memories/{mid}", headers=auth).status_code == 200
    assert client.get("/api/memories", params={"session_id": "s"}, headers=auth).json() == []

    # Missing memories are a 404, and toggling one must not create a ghost record.
    assert client.delete(f"/api/memories/{mid}", headers=auth).status_code == 404
    assert client.patch(f"/api/memories/{mid}/toggle", headers=auth).status_code == 404
    assert client.post(f"/api/memories/{mid}/feedback", json={"score": 0.5}, headers=auth).status_code == 404
    assert client.get("/api/memories", headers=auth).json() == []


# ── Dashboard ──────────────────────────────────────────────────────

def test_dashboard_stats_and_users(client, auth, api_key):
    store(client, api_key, "user.1", ["a fact", "another fact"])
    store(client, api_key, "userX1", ["third fact"])

    stats = client.get("/api/dashboard/stats", headers=auth).json()
    assert stats["total_users"] == 2 and stats["total_memories"] == 3 and stats["total_api_calls"] == 2

    users = {u["user_id"]: u["memory_count"] for u in client.get("/api/dashboard/users", headers=auth).json()}
    assert users == {"user.1": 2, "userX1": 1}

    # Search text is literal: "." must not act as a regex wildcard, and bad regex must not 500.
    found = client.get("/api/dashboard/users", params={"search": "user.1"}, headers=auth).json()
    assert [u["user_id"] for u in found] == ["user.1"]
    assert client.get("/api/dashboard/users", params={"search": "(["}, headers=auth).status_code == 200

    detail = client.get("/api/dashboard/users/user.1", headers=auth).json()
    assert len(detail["memories"]) == 2
    assert client.get("/api/dashboard/users/ghost", headers=auth).status_code == 404


def test_benchmark_runs_and_cleans_up(client, auth, llm):
    llm.reply = "Alice works at Google; she enjoys hiking in the mountains and lives in New York, leading backend on an AI CRM."
    run = client.post("/api/dashboard/eval/benchmark", headers=auth).json()
    assert run["total_cases"] == 6 and run["passed"] >= 1
    assert all("error" not in r for r in run["results"])
    assert client.get("/api/dashboard/stats", headers=auth).json()["total_memories"] == 0
    assert len(client.get("/api/dashboard/eval/benchmark/results", headers=auth).json()) == 1


def test_eval_metrics(client, auth):
    client.post("/api/chat", json={"message": "hello"}, headers=auth)
    metrics = client.get("/api/dashboard/eval/metrics", headers=auth).json()
    assert metrics["total_executions"] == 1
    assert set(metrics["node_latencies"]) >= {"memory_retrieval", "final_response"}


# ── Serving the built site ─────────────────────────────────────────

def test_built_site_is_served_next_to_the_api(tmp_path):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    import server

    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<html>app</html>")
    (tmp_path / "assets" / "app.js").write_text("console.log(1)")
    (tmp_path.parent / "secret.txt").write_text("private")

    app = FastAPI()

    @app.get("/api/ping")
    async def ping():
        return {"ok": True}

    assert server.serve_site(app, tmp_path) is True
    c = TestClient(app)
    assert c.get("/").text == "<html>app</html>"
    assert c.get("/playground").text == "<html>app</html>"        # a page inside the app
    assert c.get("/assets/app.js").text == "console.log(1)"
    assert c.get("/api/ping").json() == {"ok": True}
    assert c.get("/api/nope").status_code == 404                  # not swallowed by the site
    assert "private" not in c.get("/%2e%2e/secret.txt").text      # cannot climb out of the folder
    assert server.serve_site(FastAPI(), tmp_path / "missing") is False
