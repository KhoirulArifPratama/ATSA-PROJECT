"""Middleware ringan tanpa dependency tambahan.

- RateLimitMiddleware : batasi jumlah request per IP (in-memory).
- BodySizeLimitMiddleware : tolak upload besar sebelum dibaca.
"""

import json
import threading
import time
from collections import defaultdict, deque

from app.core.config import MAX_UPLOAD_BYTES

# Endpoint yang tidak dihitung rate limit (health check & dokumentasi).
EXEMPT_PATHS = {
    "/",
    "/api/health",
    "/api/v1/health",
    "/api/v1/db-health",
    "/openapi.json",
}
EXEMPT_PREFIXES = ("/docs", "/redoc")


def _json_response(status: int, payload: dict, extra_headers=None):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = [
        (b"content-type", b"application/json; charset=utf-8"),
        (b"content-length", str(len(body)).encode("ascii")),
    ]
    if extra_headers:
        headers.extend(extra_headers)
    return status, headers, body


def _client_ip(scope) -> str:
    headers = dict(scope.get("headers") or [])
    forwarded = headers.get(b"x-forwarded-for")
    if forwarded:
        return forwarded.split(b",")[0].strip().decode("latin-1", "ignore") or "unknown"

    client = scope.get("client")
    return client[0] if client else "unknown"


class RateLimitMiddleware:
    """Sliding-window rate limit per alamat IP.

    Catatan: penyimpanan in-memory, jadi batas berlaku per proses/instance.
    Untuk beberapa instance, gunakan rate limit di reverse proxy/Redis.
    """

    def __init__(self, app, requests: int, window_seconds: int):
        self.app = app
        self.limit = max(1, int(requests))
        self.window = max(1, int(window_seconds))
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def _is_exempt(self, path: str) -> bool:
        return path in EXEMPT_PATHS or path.startswith(EXEMPT_PREFIXES)

    def _prune(self, key: str, now: float) -> deque:
        queue = self._hits[key]
        threshold = now - self.window
        while queue and queue[0] <= threshold:
            queue.popleft()
        return queue

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or self._is_exempt(scope.get("path", "")):
            return await self.app(scope, receive, send)

        key = _client_ip(scope)
        now = time.monotonic()

        with self._lock:
            queue = self._prune(key, now)

            if len(queue) >= self.limit:
                retry_after = max(1, int(queue[0] + self.window - now))
                status, headers, body = _json_response(
                    429,
                    {
                        "detail": {
                            "code": "RATE_LIMITED",
                            "message": "Terlalu banyak permintaan. Coba lagi sebentar.",
                            "retry_after": retry_after,
                        }
                    },
                    extra_headers=[(b"retry-after", str(retry_after).encode("ascii"))],
                )
                return await self._send_raw(send, status, headers, body)

            queue.append(now)
            remaining = max(0, self.limit - len(queue))

            # Bersihkan entri lama agar memori tidak terus tumbuh.
            if len(self._hits) > 5000:
                for existing_key in list(self._hits):
                    if not self._prune(existing_key, now):
                        self._hits.pop(existing_key, None)

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                headers = list(message.get("headers") or [])
                headers.append(
                    (b"x-ratelimit-limit", str(self.limit).encode("ascii"))
                )
                headers.append(
                    (b"x-ratelimit-remaining", str(remaining).encode("ascii"))
                )
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, send_with_headers)

    @staticmethod
    async def _send_raw(send, status: int, headers, body: bytes):
        await send(
            {
                "type": "http.response.start",
                "status": status,
                "headers": headers,
            }
        )
        await send({"type": "http.response.body", "body": body})


class BodySizeLimitMiddleware:
    """Tolak request dengan Content-Length melebihi batas."""

    def __init__(self, app, max_bytes: int):
        self.app = app
        self.max_bytes = max(1, int(max_bytes))

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope.get("method") not in {
            "POST",
            "PUT",
            "PATCH",
        }:
            return await self.app(scope, receive, send)

        headers = dict(scope.get("headers") or [])
        raw_length = headers.get(b"content-length")

        if raw_length:
            try:
                length = int(raw_length)
            except ValueError:
                length = None

            if length is not None and length > self.max_bytes:
                max_mb = self.max_bytes // (1024 * 1024)
                status, out_headers, body = _json_response(
                    413,
                    {
                        "detail": {
                            "code": "FILE_TOO_LARGE",
                            "message": f"Ukuran unggahan melebihi batas {max_mb} MB.",
                        }
                    },
                )
                await send(
                    {
                        "type": "http.response.start",
                        "status": status,
                        "headers": out_headers,
                    }
                )
                await send({"type": "http.response.body", "body": body})
                return

        await self.app(scope, receive, send)


def make_rate_limiter(app, requests: int, window_seconds: int):
    return RateLimitMiddleware(app, requests, window_seconds)


def make_body_limiter(app, max_bytes: int = MAX_UPLOAD_BYTES):
    return BodySizeLimitMiddleware(app, max_bytes)
