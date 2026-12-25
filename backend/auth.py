"""Optional sign-in with GitHub.

Sign-in is switched on by setting ``GITHUB_CLIENT_ID`` and ``GITHUB_CLIENT_SECRET``
(from a GitHub OAuth app that you create, see the README). Without them the
server has no authentication at all, which suits local use.

When it is on:

* the dashboard and playground need a signed-in GitHub user
* every account gets its own private workspace (see workspace.py)
* ``GITHUB_ALLOWED_USERS`` (comma-separated usernames) limits who may sign in;
  left empty, anyone with a GitHub account can sign up
* the V1 API needs an API key, which reaches the workspace it was created in

Remember only asks GitHub who the person is. It requests no access to their
repositories or email and does not keep the GitHub access token. A sign-in is
a random token whose hash is stored in the database.
"""
import hashlib
import logging
import os
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx
from fastapi import HTTPException, Request

logger = logging.getLogger(__name__)

AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
TOKEN_URL = "https://github.com/login/oauth/access_token"
USER_URL = "https://api.github.com/user"
STATE_MINUTES = 10


class SignInError(Exception):
    """Sign-in could not be completed. The message is safe to show the person."""


def enabled():
    return bool(os.environ.get("GITHUB_CLIENT_ID") and os.environ.get("GITHUB_CLIENT_SECRET"))


def warn_if_open_to_everyone():
    if enabled() and not allowed_users():
        logger.warning("GITHUB_ALLOWED_USERS is empty: anyone with a GitHub account can sign up for a workspace")


def allowed_users():
    return {u.strip().lower() for u in os.environ.get("GITHUB_ALLOWED_USERS", "").split(",") if u.strip()}


def _session_days():
    return int(os.environ.get("SESSION_DAYS", "30"))


def _hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def _now():
    return datetime.now(timezone.utc)


def _expired(doc):
    return datetime.fromisoformat(doc["expires_at"]) < _now()


async def start_login(db):
    """Begin a sign-in. Returns the GitHub URL to send the browser to, and the state to keep in its cookie."""
    now = _now().isoformat()
    await db.oauth_states.delete_many({"expires_at": {"$lt": now}})
    await db.auth_sessions.delete_many({"expires_at": {"$lt": now}})
    state = secrets.token_urlsafe(24)
    await db.oauth_states.insert_one({
        "state_hash": _hash(state), "expires_at": (_now() + timedelta(minutes=STATE_MINUTES)).isoformat()})
    url = AUTHORIZE_URL + "?" + urlencode({
        "client_id": os.environ["GITHUB_CLIENT_ID"], "state": state, "scope": "read:user"})
    return url, state


async def fetch_github_user(code):
    """Swap the one-time code from GitHub for the person's public profile."""
    async with httpx.AsyncClient(timeout=15) as http:
        res = await http.post(TOKEN_URL, headers={"Accept": "application/json"}, data={
            "client_id": os.environ["GITHUB_CLIENT_ID"],
            "client_secret": os.environ["GITHUB_CLIENT_SECRET"],
            "code": code,
        })
        access_token = res.json().get("access_token") if res.status_code == 200 else None
        if not access_token:
            raise SignInError("GitHub did not accept the sign-in. Please try again.")
        res = await http.get(USER_URL, headers={
            "Authorization": f"Bearer {access_token}", "Accept": "application/vnd.github+json"})
        if res.status_code != 200:
            raise SignInError("Could not read your GitHub profile. Please try again.")
        return res.json()


async def finish_login(db, code, state, browser_state):
    """Complete the GitHub redirect. Returns a new session token.

    ``browser_state`` is the state kept in the cookie of the browser that began
    the sign-in. Requiring it to match stops someone from sending a victim a
    link that would sign the victim in to the sender's account.
    """
    if not state or not browser_state or not secrets.compare_digest(state, browser_state):
        raise SignInError("That sign-in link has expired. Please try again.")
    state_doc = await db.oauth_states.find_one({"state_hash": _hash(state or "")})
    # Deleting is what claims the state, so a replayed callback finds nothing to delete.
    claimed = (await db.oauth_states.delete_one({"state_hash": _hash(state or "")})).deleted_count
    if not state_doc or not claimed or _expired(state_doc) or not code:
        raise SignInError("That sign-in link has expired. Please try again.")

    profile = await fetch_github_user(code)
    login = str(profile.get("login") or "")
    if not login or profile.get("id") is None:
        raise SignInError("Could not read your GitHub profile. Please try again.")
    allowed = allowed_users()
    if allowed and login.lower() not in allowed:
        raise SignInError(f"The GitHub account {login} is not allowed to use this server.")

    user = {
        "id": f"github:{profile['id']}", "login": login,
        "name": profile.get("name") or login, "avatar_url": profile.get("avatar_url") or "",
    }
    token = secrets.token_urlsafe(32)
    await db.auth_sessions.insert_one({
        "token_hash": _hash(token), "user": user, "user_id": user["id"],
        "created_at": _now().isoformat(),
        "expires_at": (_now() + timedelta(days=_session_days())).isoformat(),
    })
    return token


def _bearer(request: Request):
    header = request.headers.get("Authorization", "")
    return header[7:] if header.startswith("Bearer ") else ""


async def current_user(request: Request, db):
    """The signed-in user, or a 401."""
    token = _bearer(request)
    doc = await db.auth_sessions.find_one({"token_hash": _hash(token)}) if token else None
    if not doc:
        raise HTTPException(status_code=401, detail="Not signed in")
    if _expired(doc):
        await db.auth_sessions.delete_one({"token_hash": doc["token_hash"]})
        raise HTTPException(status_code=401, detail="Your sign-in has expired")
    allowed = allowed_users()
    if allowed and doc["user"]["login"].lower() not in allowed:
        # Removing someone from GITHUB_ALLOWED_USERS takes effect straight away.
        raise HTTPException(status_code=401, detail="This account is no longer allowed")
    return doc["user"]


async def sign_out_everywhere(db, user_id):
    await db.auth_sessions.delete_many({"user_id": user_id})


async def sign_out(request: Request, db):
    token = _bearer(request)
    if token:
        await db.auth_sessions.delete_one({"token_hash": _hash(token)})
