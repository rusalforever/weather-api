from __future__ import annotations

import asyncio
from collections import defaultdict, deque
from time import time
from typing import Deque, Dict

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.config import settings


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Simple sliding-window rate limiter per client IP.
    Local equivalent; easy to swap for Redis/API Gateway later.
    """

    def __init__(self, app):
        super().__init__(app)
        self.limit = settings.rate_limit_requests
        self.window = settings.rate_limit_window_seconds
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = asyncio.Lock()

    async def dispatch(self, request: Request, call_next) -> Response:
        client_ip = request.client.host if request.client else "unknown"
        now = time()

        async with self._lock:
            q = self._hits[client_ip]

            while q and (now - q[0]) > self.window:
                q.popleft()

            if len(q) >= self.limit:
                retry_after = int(self.window - (now - q[0])) if q else self.window
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Rate limit exceeded"},
                    headers={"Retry-After": str(retry_after)},
                )

            q.append(now)

        return await call_next(request)
