"""HTTP middleware: trace ids, rate limiting, idempotency (§18)."""

from __future__ import annotations

import hashlib
import time
from collections import deque
from collections.abc import Awaitable, Callable
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

TRACE_HEADER = "X-Trace-Id"
IDEMPOTENCY_HEADER = "Idempotency-Key"

CallNext = Callable[[Request], Awaitable[Response]]


class RateLimiter:
    """In-memory sliding-window limiter (per key)."""

    def __init__(self, limit_per_minute: int) -> None:
        self.limit = limit_per_minute
        self.hits: dict[str, deque[float]] = {}

    def allow(self, key: str) -> bool:
        now = time.time()
        window = self.hits.setdefault(key, deque())
        while window and now - window[0] > 60:
            window.popleft()
        if len(window) >= self.limit:
            return False
        window.append(now)
        return True


class TraceMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: CallNext) -> Response:
        trace_id = (
            request.headers.get(TRACE_HEADER)
            or hashlib.sha256(f"{time.time()}{request.url}".encode()).hexdigest()[:16]
        )
        request.state.trace_id = trace_id
        response = await call_next(request)
        response.headers[TRACE_HEADER] = trace_id
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: Any, limiter: RateLimiter) -> None:
        super().__init__(app)
        self.limiter = limiter

    async def dispatch(self, request: Request, call_next: CallNext) -> Response:
        client = request.client.host if request.client else "unknown"
        if not self.limiter.allow(client):
            return JSONResponse(
                status_code=429,
                content={
                    "type": "about:blank",
                    "title": "Too Many Requests",
                    "status": 429,
                    "detail": "rate limit exceeded",
                },
            )
        return await call_next(request)


class IdempotencyMiddleware(BaseHTTPMiddleware):
    """Cache POST responses by Idempotency-Key for a TTL."""

    def __init__(self, app: Any, ttl_seconds: int) -> None:
        super().__init__(app)
        self.ttl = ttl_seconds
        self.store: dict[str, tuple[float, int, bytes]] = {}

    async def dispatch(self, request: Request, call_next: CallNext) -> Response:
        key = request.headers.get(IDEMPOTENCY_HEADER)
        if request.method != "POST" or not key:
            return await call_next(request)
        digest = hashlib.sha256(
            f"{key}:{request.url.path}:{request.url.query}".encode()
        ).hexdigest()
        cached = self.store.get(digest)
        if cached and time.time() - cached[0] < self.ttl:
            _, status, payload = cached
            return Response(content=payload, status_code=status, media_type="application/json")
        response = await call_next(request)
        if response.status_code < 400:
            body = b""
            async for chunk in response.body_iterator:  # type: ignore[attr-defined]
                body += chunk if isinstance(chunk, bytes) else chunk.encode()
            self.store[digest] = (time.time(), response.status_code, body)
            return Response(
                content=body, status_code=response.status_code, media_type="application/json"
            )
        return response
