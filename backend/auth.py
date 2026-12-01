import os
import asyncio
import bcrypt
import jwt
import logging
import urllib.request
import json
from datetime import datetime, timezone, timedelta
from fastapi import HTTPException, Request
from bson import ObjectId

logger = logging.getLogger(__name__)

JWT_ALGORITHM = "HS256"
# The frontend has no token-refresh flow, so the access token has to outlive a working session.
ACCESS_TOKEN_MINUTES = int(os.environ.get("ACCESS_TOKEN_MINUTES", "720"))
GOOGLE_SESSION_URL = "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data"


def get_jwt_secret():
    return os.environ["JWT_SECRET"]


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    # Accounts created through Google sign-in have no password hash.
    if not plain or not hashed:
        return False
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user_id: str, email: str) -> str:
    payload = {
        "sub": user_id, "email": email,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_MINUTES),
        "type": "access",
    }
    return jwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)


def create_refresh_token(user_id: str) -> str:
    payload = {
        "sub": user_id,
        "exp": datetime.now(timezone.utc) + timedelta(days=7),
        "type": "refresh",
    }
    return jwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)


def set_auth_cookies(response, access_token, refresh_token):
    response.set_cookie(key="access_token", value=access_token, httponly=True, secure=True, samesite="none", max_age=3600, path="/")
    response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, secure=True, samesite="none", max_age=604800, path="/")


async def validate_google_session(session_id: str):
    """Validate session_id with Emergent Auth and return user data."""
    req = urllib.request.Request(GOOGLE_SESSION_URL, headers={"X-Session-ID": session_id})

    def _fetch():
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode())

    try:
        # urllib is blocking, so keep it off the event loop.
        data = await asyncio.to_thread(_fetch)
    except Exception as e:
        logger.warning(f"Google auth validation failed: {e}")
        raise HTTPException(status_code=401, detail="Google auth validation failed")
    if not isinstance(data, dict) or not data.get("email"):
        raise HTTPException(status_code=401, detail="Google auth validation failed")
    return data


async def get_current_user(request: Request, db):
    """Check Bearer token first, then session_token cookie, then access_token cookie."""
    token = None

    # 1. Check Authorization header (Bearer JWT or session_token)
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:]

    # 2. Check session_token cookie (Google OAuth)
    if not token:
        token = request.cookies.get("session_token")
        if token:
            session = await db.user_sessions.find_one({"session_token": token}, {"_id": 0})
            if session:
                expires_at = session.get("expires_at")
                if isinstance(expires_at, str):
                    expires_at = datetime.fromisoformat(expires_at)
                if expires_at and expires_at.tzinfo is None:
                    expires_at = expires_at.replace(tzinfo=timezone.utc)
                if expires_at and expires_at < datetime.now(timezone.utc):
                    raise HTTPException(status_code=401, detail="Session expired")
                user = await db.auth_users.find_one({"user_id": session["user_id"]}, {"_id": 0})
                if user:
                    return {"id": user["user_id"], "email": user["email"], "name": user.get("name", ""), "role": user.get("role", "user"), "picture": user.get("picture", "")}
            raise HTTPException(status_code=401, detail="Invalid session")

    # 3. Check access_token cookie (JWT)
    if not token:
        token = request.cookies.get("access_token")

    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")

    # Try JWT decode
    try:
        payload = jwt.decode(token, get_jwt_secret(), algorithms=[JWT_ALGORITHM])
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        sub = payload.get("sub") or ""
        # Check auth_users by ObjectId (JWT users). Google users have a "user_..." id instead.
        user = None
        if ObjectId.is_valid(sub):
            user = await db.auth_users.find_one({"_id": ObjectId(sub)})
        if not user:
            # Also check by user_id (Google OAuth users migrated to JWT)
            user = await db.auth_users.find_one({"user_id": payload["sub"]}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        uid = user.get("user_id", str(user.get("_id", "")))
        return {"id": uid, "email": user["email"], "name": user.get("name", ""), "role": user.get("role", "user"), "picture": user.get("picture", "")}
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


async def seed_admin(db):
    await db.auth_users.create_index("email", unique=True)

    admin_email = os.environ.get("ADMIN_EMAIL", "admin@example.com").lower().strip()
    admin_password = os.environ.get("ADMIN_PASSWORD")
    if not admin_password:
        # Never fall back to a well-known default password.
        logger.warning("ADMIN_PASSWORD is not set; skipping admin account seeding")
        return
    existing = await db.auth_users.find_one({"email": admin_email})
    if existing is None:
        hashed = hash_password(admin_password)
        await db.auth_users.insert_one({
            "email": admin_email, "password_hash": hashed,
            "name": "Admin", "role": "admin",
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
    elif not verify_password(admin_password, existing.get("password_hash", "")):
        await db.auth_users.update_one({"email": admin_email}, {"$set": {"password_hash": hash_password(admin_password)}})

    # The Emergent test agent reads these credentials; only write them inside that environment.
    creds_dir = "/app/memory"
    if os.path.isdir(creds_dir):
        try:
            with open(os.path.join(creds_dir, "test_credentials.md"), "w") as f:
                f.write(f"Admin: {admin_email} / {admin_password}\n")
                f.write("Auth: POST /api/auth/register, /api/auth/login, /api/auth/logout, GET /api/auth/me\n")
                f.write("Google OAuth: /api/auth/google/callback?session_id=xxx\n")
        except OSError as e:
            logger.warning(f"Could not write test credentials file: {e}")
