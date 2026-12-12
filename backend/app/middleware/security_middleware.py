import time
from collections import defaultdict, deque
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from app.config import get_settings

settings = get_settings()


class RateLimitAndSecurityMiddleware(BaseHTTPMiddleware):
    """Applies sliding-window per-IP rate limiting and baseline HTTP security headers."""

    def __init__(self, app, requests_per_minute: int = settings.RATE_LIMIT_REQUESTS_PER_MINUTE):
        super().__init__(app)
        self.requests_per_minute = max(10, requests_per_minute)
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next) -> Response:
        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        window_start = now - 60.0

        # Skip rate limiting for health & OpenAPI docs during local use
        path = request.url.path
        if not (path.startswith("/health") or path.startswith("/docs") or path.startswith("/openapi.json")):
            bucket = self._buckets[client_ip]
            while bucket and bucket[0] < window_start:
                bucket.popleft()
            if len(bucket) >= self.requests_per_minute:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Rate limit exceeded. Please wait a minute before retrying."},
                )
            bucket.append(now)

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(self), camera=(self)"
        return response
