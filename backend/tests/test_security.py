"""Protections for a server that anyone can sign up to."""
import pytest

import server
from test_auth import finish, github, sign_in, start  # noqa: F401  (github is a fixture)
from test_workspaces import accounts, make_agent  # noqa: F401


def test_security_headers(client):
    res = client.get("/api/")
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["x-frame-options"] == "DENY"
    assert res.headers["referrer-policy"] == "no-referrer"
    assert res.headers["cache-control"] == "no-store"
    csp = res.headers["content-security-policy"]
    assert "script-src 'self'" in csp and "frame-ancestors 'none'" in csp and "unsafe-eval" not in csp
    assert "strict-transport-security" not in res.headers
    assert "strict-transport-security" in client.get("/api/", headers={"X-Forwarded-Proto": "https"}).headers
    assert "content-security-policy" not in client.get("/docs").headers


def test_large_requests_are_refused(client):
    res = client.post("/api/chat", content=b"x" * (1024 * 1024 + 1), headers={"Content-Type": "application/json"})
    assert res.status_code == 413


def test_sign_in_must_finish_in_the_browser_that_started_it(client, github):
    # An attacker starts a sign-in and sends the finishing link to a victim, whose browser has no cookie.
    state = start(client)
    cookie = client.cookies.get("remember_signin")
    assert cookie == state
    client.cookies.clear()
    assert "token" not in finish(client, state)
    # A different cookie does not help, and the state cannot be reused afterwards.
    state = start(client)
    client.cookies.set("remember_signin", "something-else", domain="testserver.local", path="/api/auth")
    assert "token" not in finish(client, state)
    # The normal flow works and clears the cookie.
    assert "token" in finish(client, start(client))
    assert not client.cookies.get("remember_signin")


def test_sign_in_cookie_flags(client, github):
    res = client.get("/api/auth/github/login", follow_redirects=False, headers={"X-Forwarded-Proto": "https"})
    cookie = res.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie and "secure" in cookie and "path=/api/auth" in cookie


def test_expired_sign_in_records_are_removed(client, github, monkeypatch):
    import asyncio
    import auth as auth_module
    from datetime import timedelta
    headers = sign_in(client)
    start(client)
    real_now = auth_module._now
    monkeypatch.setattr(auth_module, "_now", lambda: real_now() + timedelta(days=60))
    start(client)
    assert client.get("/api/auth/me", headers=headers).status_code == 401
    assert asyncio.run(server.db.auth_sessions.count_documents({})) == 0
    assert asyncio.run(server.db.oauth_states.count_documents({})) == 1


def test_rate_limits(client, accounts, monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "5")
    alice, bob = accounts("alice"), accounts("bob")
    codes = [client.get("/api/agents", headers=alice).status_code for _ in range(7)]
    assert codes == [200] * 5 + [429] * 2
    assert client.get("/api/agents", headers=bob).status_code == 200  # counted per account

    server.rate_limiter.reset()
    codes = [client.get("/api/auth/github/login", follow_redirects=False).status_code for _ in range(22)]
    assert codes == [302] * 20 + [429] * 2


def test_no_rate_limit_when_sign_in_is_off(client):
    assert all(client.get("/api/agents").status_code == 200 for _ in range(320))


def test_workspace_size_limits(client, accounts, monkeypatch, llm):
    monkeypatch.setenv("MAX_AGENTS_PER_WORKSPACE", "1")
    monkeypatch.setenv("MAX_API_KEYS_PER_WORKSPACE", "2")
    monkeypatch.setenv("MAX_MEMORIES_PER_WORKSPACE", "3")
    alice, bob = accounts("alice"), accounts("bob")
    key = {"X-API-Key": make_agent(client, alice, "one")["api_key"]}
    assert client.post("/api/agents", json={"name": "two"}, headers=alice).status_code == 403
    assert client.post("/api/dashboard/api-keys", json={"name": "k"}, headers=alice).status_code == 200
    assert client.post("/api/dashboard/api-keys", json={"name": "k"}, headers=alice).status_code == 403

    def store(n, headers=key):
        return client.post("/api/v1/memories", json={"user_id": "u", "memories": [f"fact {n} {i}" for i in range(2)]}, headers=headers)

    assert store(1).status_code == 200
    assert store(2).status_code == 403  # would make four
    # Chat keeps working at the limit; it just stores no more than fits.
    llm.extracted = ["new a", "new b", "new c"]
    assert client.post("/api/v1/chat", json={"user_id": "u", "message": "hi"}, headers=key).json()["new_memories"] == 1
    assert client.post("/api/v1/chat", json={"user_id": "u", "message": "hi"}, headers=key).json()["new_memories"] == 0
    # Another account has its own allowance.
    assert client.post("/api/agents", json={"name": "bob's"}, headers=bob).status_code == 200


def test_benchmark_counts_every_model_request(client, accounts, monkeypatch):
    monkeypatch.setenv("SHARED_MODEL_DAILY_LIMIT", "3")
    res = client.post("/api/dashboard/eval/benchmark", headers=accounts("alice"))
    assert res.status_code == 429 and "own model key" in res.json()["detail"]


def test_delete_account_erases_one_workspace_only(client, accounts, llm, monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "s")
    alice, bob = accounts("alice"), accounts("bob")
    alice_second_device = accounts("alice")
    alice_key = {"X-API-Key": make_agent(client, alice, "A")["api_key"]}
    bob_key = {"X-API-Key": make_agent(client, bob, "B")["api_key"]}
    for key in (alice_key, bob_key):
        client.post("/api/v1/memories", json={"user_id": "u", "memories": ["a fact"]}, headers=key)
    llm.extracted = ["playground fact"]
    client.post("/api/chat", json={"message": "hi", "session_id": "s"}, headers=alice)

    assert client.delete("/api/account", headers=alice).status_code == 200

    # Alice is signed out everywhere and her keys are dead.
    assert client.get("/api/agents", headers=alice).status_code == 401
    assert client.get("/api/agents", headers=alice_second_device).status_code == 401
    assert client.get("/api/v1/users/u/memories", headers=alice_key).status_code == 401
    # Signing in again finds an empty workspace.
    again = accounts("alice")
    assert all(v == 0 for v in client.get("/api/dashboard/stats", headers=again).json().values())
    assert client.get("/api/memories", headers=again).json() == []
    # Nothing of hers is left in the database.
    import asyncio
    for name in server.WORKSPACE_COLLECTIONS:
        assert asyncio.run(server.db[name].count_documents({"workspace": "github:1"})) == 0, name
    # Bob is untouched.
    assert len(client.get("/api/agents", headers=bob).json()) == 1
    assert len(client.get("/api/v1/users/u/memories", headers=bob_key).json()) == 1


def test_no_account_to_delete_when_sign_in_is_off(client):
    client.post("/api/agents", json={"name": "local"})
    assert client.delete("/api/account").status_code == 404
    assert len(client.get("/api/agents").json()) == 1


def test_site_files_cannot_escape_their_folder(client, tmp_path):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    site = tmp_path / "site"
    site.mkdir()
    (site / "index.html").write_text("<div id=root></div>")
    (tmp_path / "secret.txt").write_text("top secret")
    app = FastAPI()
    assert server.serve_site(app, site)
    with TestClient(app) as c:
        for path in ("/../secret.txt", "/..%2Fsecret.txt", "/%2e%2e/secret.txt", "//etc/passwd"):
            assert "top secret" not in c.get(path).text and "root:" not in c.get(path).text
