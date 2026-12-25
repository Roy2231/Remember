"""Each signed-in account has a private workspace, and may bring its own model key."""
import asyncio
import json

import httpx
import pytest

import auth as auth_module
import personal_model
import server
from test_auth import finish, start


@pytest.fixture
def accounts(client, monkeypatch):
    """Sign-in switched on. Returns sign_in(name) -> headers for that GitHub account."""
    monkeypatch.setenv("GITHUB_CLIENT_ID", "client-id")
    monkeypatch.setenv("GITHUB_CLIENT_SECRET", "client-secret")
    monkeypatch.delenv("GITHUB_ALLOWED_USERS", raising=False)
    profiles = {"alice": {"id": 1, "login": "alice"}, "bob": {"id": 2, "login": "bob"}}

    async def fake_fetch(code):
        return dict(profiles[code])

    monkeypatch.setattr(auth_module, "fetch_github_user", fake_fetch)

    def sign_in(name):
        return {"Authorization": "Bearer " + finish(client, start(client), code=name)["token"][0]}

    return sign_in


def make_agent(client, headers, name):
    res = client.post("/api/agents", json={"name": name}, headers=headers)
    assert res.status_code == 200, res.text
    return res.json()


def test_dashboard_data_is_private_to_each_account(client, accounts, llm):
    alice, bob = accounts("alice"), accounts("bob")
    agent = make_agent(client, alice, "Alice agent")
    llm.extracted = ["Alice likes tea"]
    chat = client.post("/api/chat", json={"message": "I like tea", "session_id": "s1"}, headers=alice).json()
    memory_id = client.get("/api/memories", headers=alice).json()[0]["id"]

    # Alice sees her own things.
    assert [a["name"] for a in client.get("/api/agents", headers=alice).json()] == ["Alice agent"]
    assert len(client.get("/api/sessions", headers=alice).json()) == 1
    assert client.get("/api/dashboard/stats", headers=alice).json()["total_memories"] == 1

    # Bob sees none of them, in lists or by id.
    for path in ("/api/agents", "/api/sessions", "/api/memories", "/api/chat/history", "/api/dashboard/api-keys",
                 "/api/dashboard/users", "/api/dashboard/eval/benchmark/results"):
        assert client.get(path, headers=bob).json() == [], path
    stats = client.get("/api/dashboard/stats", headers=bob).json()
    assert all(v == 0 for v in stats.values()), stats
    assert client.get(f"/api/agents/{agent['id']}", headers=bob).status_code == 404
    assert client.get(f"/api/execution/{chat['execution_id']}", headers=bob).status_code == 404
    assert client.get("/api/memories", params={"session_id": "s1"}, headers=bob).json() == []

    # Bob cannot change or delete them either.
    assert client.delete(f"/api/agents/{agent['id']}", headers=bob).status_code == 404
    assert client.delete(f"/api/memories/{memory_id}", headers=bob).status_code == 404
    assert client.patch(f"/api/memories/{memory_id}/toggle", headers=bob).status_code == 404
    assert client.post(f"/api/memories/{memory_id}/feedback", json={"score": 0}, headers=bob).status_code == 404
    client.delete("/api/sessions/s1", headers=bob)
    assert len(client.get("/api/sessions", headers=alice).json()) == 1
    assert len(client.get("/api/chat/history", headers=alice).json()) == 1
    assert len(client.get("/api/memories", headers=alice).json()) == 1


def test_api_keys_reach_only_their_own_account(client, accounts, llm):
    alice, bob = accounts("alice"), accounts("bob")
    alice_key = {"X-API-Key": make_agent(client, alice, "A")["api_key"]}
    bob_key = {"X-API-Key": make_agent(client, bob, "B")["api_key"]}
    bob_plain = {"X-API-Key": client.post("/api/dashboard/api-keys", json={"name": "k"}, headers=bob).json()["key"]}

    # Both accounts have an end user with the same id.
    client.post("/api/v1/memories", json={"user_id": "u1", "memories": ["Alice secret"]}, headers=alice_key)
    client.post("/api/v1/memories", json={"user_id": "u1", "memories": ["Bob note"]}, headers=bob_key)

    def texts(key):
        return [m["text"] for m in client.get("/api/v1/users/u1/memories", headers=key).json()]

    assert texts(alice_key) == ["Alice secret"]
    assert texts(bob_key) == ["Bob note"]
    assert texts(bob_plain) == ["Bob note"]

    # The model is never shown another account's memories.
    llm.calls.clear()
    client.post("/api/v1/chat", json={"user_id": "u1", "message": "what do you know?"}, headers=bob_key)
    client.post("/api/v1/hook/context", json={"user_id": "u1", "message": "what do you know?"}, headers=bob_plain)
    assert "Alice secret" not in json.dumps(llm.calls)

    # Each dashboard lists its own end user and its own memory.
    assert [m["text"] for m in client.get("/api/dashboard/users/u1", headers=alice).json()["memories"]] == ["Alice secret"]
    assert [u["user_id"] for u in client.get("/api/dashboard/users", headers=bob).json()] == ["u1"]
    assert client.get("/api/dashboard/stats", headers=alice).json()["total_memories"] == 1

    # A revoked key stops working, and only its owner can revoke it.
    key_id = client.get("/api/dashboard/api-keys", headers=alice).json()[0]["id"]
    assert client.delete(f"/api/dashboard/api-keys/{key_id}", headers=bob).status_code == 404
    assert client.delete(f"/api/dashboard/api-keys/{key_id}", headers=alice).status_code == 200
    assert client.get("/api/v1/users/u1/memories", headers=alice_key).status_code == 401


def test_data_from_before_sign_in_stays_out_of_accounts(client, accounts, monkeypatch, llm):
    monkeypatch.delenv("GITHUB_CLIENT_ID")
    client.post("/api/agents", json={"name": "Local agent"})
    client.post("/api/v1/memories", json={"user_id": "u1", "memories": ["local memory"]})
    assert len(client.get("/api/agents").json()) == 1
    monkeypatch.setenv("GITHUB_CLIENT_ID", "client-id")
    alice = accounts("alice")
    assert client.get("/api/agents", headers=alice).json() == []
    assert client.get("/api/dashboard/stats", headers=alice).json()["total_memories"] == 0


@pytest.mark.anyio
async def test_documents_without_a_workspace_become_local():
    from store import Database
    import workspace
    db = Database()
    await db.agents.insert_one({"id": "old"})
    await workspace.adopt_unowned(db, ["agents"])
    workspace.use(workspace.LOCAL)
    assert (await workspace.WorkspaceDatabase(lambda: db).agents.find_one({"id": "old"})) == {"id": "old", "_id": (await db.agents.find_one({}))["_id"]}


# ── An account's own model key ──────────────────────────────────────

@pytest.fixture
def provider(monkeypatch):
    """Stands in for the model service. Records the requests it receives."""
    monkeypatch.setenv("SECRET_KEY", "test-secret")
    seen = []

    def handler(request):
        seen.append(request)
        if request.headers["authorization"] != "Bearer sk-alice-good-key":
            return httpx.Response(401, json={"error": "bad key"})
        body = json.loads(request.content)
        system = body["messages"][0]["content"]
        text = '{"score": 0.9, "reason": "r"}' if "relevance scorer" in system else "[]" if "JSON array" in system else "reply from alice's model"
        return httpx.Response(200, json={"choices": [{"message": {"content": text}}]})

    monkeypatch.setattr(personal_model, "transport", httpx.MockTransport(handler))
    return seen


GOOD = {"provider": "openrouter", "model": "google/gemma", "api_key": "sk-alice-good-key"}


def test_own_model_key_is_used_only_for_that_account(client, accounts, provider, llm):
    alice, bob = accounts("alice"), accounts("bob")
    before = client.get("/api/settings/model", headers=alice).json()
    assert before["can_store"] and before["own"] is None and before["shared"]["available"]
    assert {p["id"] for p in before["providers"]} == set(personal_model.PROVIDERS)

    # A wrong key is rejected and nothing is saved.
    bad = client.put("/api/settings/model", json={**GOOD, "api_key": "sk-wrong-key"}, headers=alice)
    assert bad.status_code == 400 and "did not work" in bad.json()["detail"]
    assert client.put("/api/settings/model", json={**GOOD, "provider": "evil"}, headers=alice).status_code == 400
    assert client.get("/api/settings/model", headers=alice).json()["own"] is None

    saved = client.put("/api/settings/model", json=GOOD, headers=alice)
    assert saved.status_code == 200, saved.text
    assert saved.json()["key_preview"] == "sk-ali...-key" and "sk-alice-good-key" not in saved.text
    assert provider[-1].url == "https://openrouter.ai/api/v1/chat/completions"

    # Alice's requests now go to her model; Bob's still use the server's.
    assert [m["id"] for m in client.get("/api/models", headers=alice).json()] == ["own:google/gemma"]
    llm.calls.clear()
    reply = client.post("/api/chat", json={"message": "hello", "session_id": "s"}, headers=alice).json()
    assert reply["response"] == "reply from alice's model" and llm.calls == []
    assert client.post("/api/chat", json={"message": "hello", "session_id": "s"}, headers=bob).json()["response"] == "Fake reply"
    assert client.get("/api/settings/model", headers=bob).json()["own"] is None

    # So do requests made with her API key.
    key = {"X-API-Key": make_agent(client, alice, "A")["api_key"]}
    assert client.post("/api/v1/chat", json={"user_id": "u", "message": "hi"}, headers=key).json()["response"] == "reply from alice's model"

    # The key is stored encrypted and is never sent back.
    raw = json.dumps(asyncio.run(server.db.settings.find({}).to_list(10)))
    assert "sk-alice-good-key" not in raw and "key_encrypted" in raw
    assert "sk-alice-good-key" not in client.get("/api/settings/model", headers=alice).text

    assert client.delete("/api/settings/model", headers=alice).status_code == 200
    assert client.post("/api/chat", json={"message": "hello", "session_id": "s"}, headers=alice).json()["response"] == "Fake reply"


def test_own_anthropic_key(client, accounts, monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "test-secret")
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "https://elsewhere.example")
    seen = []

    def handler(request):
        seen.append(request)
        if request.headers.get("x-api-key") != "sk-ant-alice-key":
            return httpx.Response(401, json={"error": {"message": "invalid x-api-key"}})
        return httpx.Response(200, json={"content": [{"type": "text", "text": "reply from claude"}]})

    monkeypatch.setattr(personal_model, "transport", httpx.MockTransport(handler))
    alice = accounts("alice")
    body = {"provider": "anthropic", "model": "claude-haiku-5-5", "api_key": "sk-ant-alice-key"}
    assert client.put("/api/settings/model", json={**body, "api_key": "sk-ant-wrong"}, headers=alice).status_code == 400
    saved = client.put("/api/settings/model", json=body, headers=alice)
    assert saved.status_code == 200 and saved.json()["provider_label"] == "Anthropic", saved.text
    reply = client.post("/api/chat", json={"message": "hello", "session_id": "s"}, headers=alice).json()
    assert reply["response"] == "reply from claude"
    assert all(str(r.url) == "https://api.anthropic.com/v1/messages" for r in seen)
    assert json.loads(seen[-1].content)["model"] == "claude-haiku-5-5"


def test_saved_key_is_ignored_when_the_server_secret_changes(client, accounts, provider, monkeypatch):
    alice = accounts("alice")
    assert client.put("/api/settings/model", json=GOOD, headers=alice).status_code == 200
    monkeypatch.setenv("SECRET_KEY", "a-different-secret")
    assert client.get("/api/settings/model", headers=alice).json()["own"] is None
    assert client.post("/api/chat", json={"message": "hello", "session_id": "s"}, headers=alice).json()["response"] == "Fake reply"


def test_keys_cannot_be_saved_without_a_server_secret(client, accounts, monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    alice = accounts("alice")
    assert client.get("/api/settings/model", headers=alice).json()["can_store"] is False
    assert client.put("/api/settings/model", json=GOOD, headers=alice).status_code == 400


def test_shared_model_has_a_daily_limit_per_account(client, accounts, provider, monkeypatch):
    monkeypatch.setenv("SHARED_MODEL_DAILY_LIMIT", "2")
    alice, bob = accounts("alice"), accounts("bob")

    def chat(headers):
        return client.post("/api/chat", json={"message": "hello", "session_id": "s"}, headers=headers)

    assert chat(alice).status_code == 200 and chat(alice).status_code == 200
    third = chat(alice)
    assert third.status_code == 429 and "own model key" in third.json()["detail"]
    assert client.get("/api/settings/model", headers=alice).json()["shared"] == {"available": True, "daily_limit": 2, "used_today": 2}
    assert chat(bob).status_code == 200  # counted per account

    # With her own key Alice is no longer limited.
    assert client.put("/api/settings/model", json=GOOD, headers=alice).status_code == 200
    assert chat(alice).status_code == 200


def test_no_limit_and_one_workspace_when_sign_in_is_off(client, monkeypatch):
    monkeypatch.setenv("SHARED_MODEL_DAILY_LIMIT", "1")
    for _ in range(3):
        assert client.post("/api/chat", json={"message": "hello", "session_id": "s"}).status_code == 200


def test_clear_error_when_no_model_is_available(client, accounts, monkeypatch):
    import llm as llm_module
    monkeypatch.setattr(llm_module, "server_models", lambda: {})
    monkeypatch.setenv("SECRET_KEY", "s")
    res = client.post("/api/chat", json={"message": "hello", "session_id": "s"}, headers=accounts("alice"))
    assert res.status_code == 400 and "Model & account page" in res.json()["detail"]
