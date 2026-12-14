"""Request size limiting and a simple in-memory rate limiter."""
from __future__ import annotations

import json
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

from app.config import get_settings


class BodySizeLimitMiddleware:
    """Pure ASGI middleware: rejects bodies larger than MAX_BODY_BYTES with HTTP 413."""

    def __init__(self, app, max_bytes: int):
        self.app = app
        self.max_bytes = max_bytes

    async def _reject(self, send) -> None:
        body = json.dumps({"detail": f"Request body too large (limit {self.max_bytes} bytes).",
                           "code": "payload_too_large"}).encode()
        await send({"type": "http.response.start", "status": 413,
                    "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]})
        await send({"type": "http.response.body", "body": body})

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        for name, value in scope.get("headers", []):
            if name == b"content-length":
                try:
                    if int(value) > self.max_bytes:
                        return await self._reject(send)
                except ValueError:
                    return await self._reject(send)

        received = 0
        too_large = False

        async def limited_receive():
            nonlocal received, too_large
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    too_large = True
                    raise HTTPException(status_code=413, detail="Request body too large.")
            return message

        try:
            await self.app(scope, limited_receive, send)
        except HTTPException:
            if too_large:
                await self._reject(send)
            else:
                raise


class RateLimiter:
    """Sliding one-minute window per client IP. Suitable for a single-process deployment."""

    def __init__(self, name: str):
        self.name = name
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def __call__(self, request: Request) -> None:
        limit = get_settings().rate_limit_per_minute
        if limit <= 0:
            return
        key = request.client.host if request.client else "unknown"
        now = time.monotonic()
        with self._lock:
            hits = self._hits[key]
            while hits and now - hits[0] > 60:
                hits.popleft()
            if len(hits) >= limit:
                retry = max(1, int(60 - (now - hits[0])) + 1)
                raise HTTPException(
                    status_code=429,
                    detail=f"Too many requests. Limit is {limit} per minute; try again in {retry} seconds.",
                    headers={"Retry-After": str(retry)},
                )
            hits.append(now)


analyze_rate_limit = RateLimiter("analyze")
export_rate_limit = RateLimiter("export")
