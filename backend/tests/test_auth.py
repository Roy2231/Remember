"""Optional GitHub sign-in. GitHub itself is replaced by a stub."""
from urllib.parse import parse_qs, urlparse

import pytest

import auth as auth_module


@pytest.fixture
def github(monkeypatch):
    """Switch sign-in on, with GitHub answering as the profile in the returned dict."""
    monkeypatch.setenv("GITHUB_CLIENT_ID", "client-id")
    monkeypatch.setenv("GITHUB_CLIENT_SECRET", "client-secret")
    monkeypatch.delenv("GITHUB_ALLOWED_USERS", raising=False)
    profile = {"id": 42, "login": "Octo", "name": "Octo Cat", "avatar_url": "https://example.com/a.png"}

    async def fake_fetch(code):
        if code != "good-code":
            raise auth_module.SignInError("GitHub did not accept the sign-in. Please try again.")
        return dict(profile)

    monkeypatch.setattr(auth_module, "fetch_github_user", fake_fetch)
    return profile


def start(client):
    res = client.get("/api/auth/github/login", follow_redirects=False)
    assert res.status_code == 302
    url = urlparse(res.headers["location"])
    assert url.netloc == "github.com"
    query = parse_qs(url.query)
    assert query["client_id"] == ["client-id"] and query["scope"] == ["read:user"]
    return query["state"][0]


def finish(client, state, code="good-code"):
    res = client.get("/api/auth/github/callback", params={"code": code, "state": state}, follow_redirects=False)
    assert res.status_code == 302
    path, _, fragment = res.headers["location"].partition("#")
    assert path == "/login"
    return parse_qs(fragment)


def sign_in(client):
    return {"Authorization": "Bearer " + finish(client, start(client))["token"][0]}


def test_everything_is_open_when_sign_in_is_off(client):
    assert client.get("/api/auth/config").json() == {"enabled": False, "provider": None}
    assert client.get("/api/dashboard/stats").status_code == 200
    assert client.get("/api/auth/github/login", follow_redirects=False).status_code == 404
    assert client.post("/api/v1/memories", json={"user_id": "u", "memories": ["x"]}).status_code == 200


def test_dashboard_needs_sign_in_when_switched_on(client, github):
    assert client.get("/api/auth/config").json() == {"enabled": True, "provider": "github"}
    for method, path in (("get", "/api/dashboard/stats"), ("get", "/api/sessions"), ("get", "/api/agents"),
                         ("get", "/api/memories"), ("post", "/api/dashboard/api-keys")):
        assert getattr(client, method)(path).status_code == 401, path
    assert client.get("/api/dashboard/stats", headers={"Authorization": "Bearer nope"}).status_code == 401
    assert client.get("/api/models").status_code == 200

    headers = sign_in(client)
    assert client.get("/api/dashboard/stats", headers=headers).status_code == 200
    me = client.get("/api/auth/me", headers=headers).json()
    assert me == {"id": "github:42", "login": "Octo", "name": "Octo Cat", "avatar_url": "https://example.com/a.png"}


def test_v1_needs_a_key_when_sign_in_is_on(client, github):
    body = {"user_id": "u", "memories": ["x"]}
    assert client.post("/api/v1/memories", json=body).status_code == 401
    headers = sign_in(client)
    # A dashboard sign-in is not an API key.
    assert client.post("/api/v1/memories", json=body, headers=headers).status_code == 401
    key = client.post("/api/dashboard/api-keys", json={"name": "k"}, headers=headers).json()["key"]
    assert client.post("/api/v1/memories", json=body, headers={"X-API-Key": key}).status_code == 200


def test_state_is_required_single_use_and_bad_codes_fail(client, github):
    assert "error" in finish(client, "made-up-state")
    state = start(client)
    assert "error" in finish(client, state, code="bad-code")
    # The failed attempt used the state up.
    assert "error" in finish(client, state)
    state = start(client)
    assert "token" in finish(client, state)
    assert "error" in finish(client, state)


def test_allow_list(client, github, monkeypatch):
    monkeypatch.setenv("GITHUB_ALLOWED_USERS", "someone-else, another")
    result = finish(client, start(client))
    assert "token" not in result and "Octo" in result["error"][0]

    monkeypatch.setenv("GITHUB_ALLOWED_USERS", "someone-else, octo")
    headers = sign_in(client)
    assert client.get("/api/dashboard/stats", headers=headers).status_code == 200
    # Taking someone off the list locks them out at once.
    monkeypatch.setenv("GITHUB_ALLOWED_USERS", "someone-else")
    assert client.get("/api/dashboard/stats", headers=headers).status_code == 401


def test_sign_out_and_expiry(client, github, monkeypatch):
    headers = sign_in(client)
    assert client.post("/api/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401

    monkeypatch.setenv("SESSION_DAYS", "-1")
    assert client.get("/api/auth/me", headers=sign_in(client)).status_code == 401


def test_tokens_are_stored_hashed(client, github):
    import asyncio
    import server
    token = sign_in(client)["Authorization"][7:]
    docs = asyncio.run(server.db.auth_sessions.find({}).to_list(10))
    assert len(docs) == 1 and token not in str(docs[0])
