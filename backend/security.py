"""Protections every response and request gets, whoever is asking.

* security headers, so browsers refuse to run injected scripts or frame the site
* a cap on request size
* a small in-memory request counter used for rate limits
"""
import time
from collections import defaultdict, deque

MAX_BODY_BYTES = 1024 * 1024

# Scripts and connections only from the site itself. Styles allow inline because
# the UI library sets style attributes. Avatars come from GitHub.
CONTENT_SECURITY_POLICY = "; ".join([
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: https://avatars.githubusercontent.com",
    "connect-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
])
# The interactive API reference loads its viewer from a CDN, so it keeps the browser defaults.
NO_CSP_PATHS = ("/docs", "/redoc")


def is_https(scope_or_request_headers, scheme):
    """True when the visitor reached us over HTTPS, including through a host's proxy."""
    return (scope_or_request_headers.get("x-forwarded-proto") or scheme).split(",")[0].strip() == "https"


class SecurityMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = {k.decode("latin-1"): v.decode("latin-1") for k, v in scope.get("headers", [])}
        path = scope.get("path", "")

        length = headers.get("content-length", "")
        if length.isdigit() and int(length) > MAX_BODY_BYTES:
            await send({"type": "http.response.start", "status": 413,
                        "headers": [(b"content-type", b"application/json")]})
            await send({"type": "http.response.body", "body": b'{"detail":"Request is too large"}'})
            return

        extra = {
            "x-content-type-options": "nosniff",
            "x-frame-options": "DENY",
            "referrer-policy": "no-referrer",
            "permissions-policy": "camera=(), microphone=(), geolocation=()",
        }
        if not path.startswith(NO_CSP_PATHS):
            extra["content-security-policy"] = CONTENT_SECURITY_POLICY
        if path.startswith("/api/"):
            # Replies can hold keys and tokens; they must never be kept by a browser or proxy cache.
            extra["cache-control"] = "no-store"
        if is_https(headers, scope.get("scheme", "http")):
            extra["strict-transport-security"] = "max-age=31536000; includeSubDomains"

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                present = {k.lower() for k, _ in message.get("headers", [])}
                message = {**message, "headers": list(message.get("headers", [])) + [
                    (k.encode(), v.encode()) for k, v in extra.items() if k.encode() not in present]}
            await send(message)

        await self.app(scope, receive, send_with_headers)


class RateLimiter:
    """Counts recent requests per key in memory. Good for one server process, which is all Remember runs."""

    def __init__(self):
        self._hits = defaultdict(deque)

    def allow(self, key, limit, window_seconds=60):
        """Record one request. False when ``key`` already made ``limit`` requests in the window."""
        if limit <= 0:
            return True
        now = time.monotonic()
        hits = self._hits[key]
        while hits and hits[0] <= now - window_seconds:
            hits.popleft()
        if len(hits) >= limit:
            return False
        hits.append(now)
        if len(self._hits) > 50_000:  # forget idle keys so the table cannot grow without end
            for k in [k for k, v in self._hits.items() if not v or v[-1] <= now - window_seconds]:
                del self._hits[k]
        return True

    def reset(self):
        self._hits.clear()
