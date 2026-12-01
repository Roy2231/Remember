import server
from conftest import register


def test_register_login_and_me(client):
    headers = register(client, "Dev@Example.com", "secret123")
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "dev@example.com"

    assert client.post("/api/auth/login", json={"email": "dev@example.com", "password": "secret123"}).status_code == 200
    assert client.post("/api/auth/login", json={"email": "dev@example.com", "password": "wrong"}).status_code == 401


def test_register_validation(client):
    register(client, "dup@example.com")
    assert client.post("/api/auth/register", json={"email": "dup@example.com", "password": "secret123"}).status_code == 400
    assert client.post("/api/auth/register", json={"email": "not-an-email", "password": "secret123"}).status_code == 400
    assert client.post("/api/auth/register", json={"email": "a@b.co", "password": "123"}).status_code == 400


def test_admin_is_seeded_from_env(client):
    res = client.post("/api/auth/login", json={"email": "admin@example.com", "password": "admin-test-password"})
    assert res.status_code == 200
    assert res.json()["role"] == "admin"
    # The old hard-coded default must not work.
    assert client.post("/api/auth/login", json={"email": "admin@example.com", "password": "admin123"}).status_code == 401


def test_dashboard_and_playground_require_login(client):
    for method, path in [
        ("get", "/api/sessions"), ("post", "/api/sessions"), ("get", "/api/memories"),
        ("get", "/api/chat/history"), ("get", "/api/dashboard/stats"), ("get", "/api/dashboard/users"),
        ("get", "/api/dashboard/api-keys"), ("get", "/api/dashboard/eval/metrics"),
        ("post", "/api/dashboard/eval/benchmark"), ("get", "/api/agents"),
    ]:
        assert getattr(client, method)(path).status_code == 401, path
    assert client.post("/api/chat", json={"message": "hi"}).status_code == 401
    assert client.post("/api/dashboard/api-keys", json={"name": "x"}).status_code == 401
    assert client.delete("/api/memories/anything").status_code == 401


def test_bad_tokens_are_rejected(client):
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_google_user_token_works(client, monkeypatch):
    """Google users have a non-ObjectId id; their JWT used to crash with a 500."""
    async def fake_validate(session_id):
        return {"email": "g@example.com", "name": "G", "picture": "", "session_token": ""}
    monkeypatch.setattr(server, "validate_google_session", fake_validate)

    res = client.get("/api/auth/google/callback", params={"session_id": "abc"})
    assert res.status_code == 200
    headers = {"Authorization": f"Bearer {res.json()['token']}"}
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "g@example.com"

    # A Google-only account has no password: password login is a clean 401, not a crash.
    assert client.post("/api/auth/login", json={"email": "g@example.com", "password": "x"}).status_code == 401


def test_forgot_password_does_not_leak_token(client):
    register(client, "victim@example.com", "original1")
    res = client.post("/api/auth/forgot-password", json={"email": "victim@example.com"})
    assert res.status_code == 200
    assert "reset_token" not in res.json()
    # Same response whether or not the account exists.
    assert client.post("/api/auth/forgot-password", json={"email": "nobody@example.com"}).json() == res.json()


def test_password_reset_flow(client, monkeypatch):
    monkeypatch.setattr(server, "DEV_RETURN_RESET_TOKEN", True)
    register(client, "reset@example.com", "original1")
    first = client.post("/api/auth/forgot-password", json={"email": "reset@example.com"}).json()["reset_token"]
    second = client.post("/api/auth/forgot-password", json={"email": "reset@example.com"}).json()["reset_token"]

    assert client.post("/api/auth/reset-password", json={"token": "wrong", "new_password": "newpass1"}).status_code == 400
    assert client.post("/api/auth/reset-password", json={"token": first, "new_password": "123"}).status_code == 400
    assert client.post("/api/auth/reset-password", json={"token": first, "new_password": "newpass1"}).status_code == 200

    assert client.post("/api/auth/login", json={"email": "reset@example.com", "password": "newpass1"}).status_code == 200
    assert client.post("/api/auth/login", json={"email": "reset@example.com", "password": "original1"}).status_code == 401
    # Used token and every other outstanding token are dead.
    for token in (first, second):
        assert client.post("/api/auth/reset-password", json={"token": token, "new_password": "another1"}).status_code == 400
