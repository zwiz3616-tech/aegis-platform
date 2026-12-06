import os
import time
from collections import defaultdict

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

_WINDOW_SECONDS = 60
_LIMITS = {"/api/v1/auth/login": 10, "/api/v1/auth/register-organization": 5, "/api/v1/conversations": 30}
_DEFAULT_LIMIT = 300

_buckets: dict[tuple[str, str], list[float]] = defaultdict(list)


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if os.environ.get("AEGIS_TESTING") == "1":
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        path_key = next((p for p in _LIMITS if request.url.path.startswith(p)), None)
        limit = _LIMITS.get(path_key, _DEFAULT_LIMIT)

        key = (client_ip, path_key or request.url.path)
        now = time.monotonic()
        bucket = _buckets[key]
        while bucket and now - bucket[0] > _WINDOW_SECONDS:
            bucket.pop(0)

        if len(bucket) >= limit:
            return JSONResponse(
                status_code=429,
                content={"error": {"code": "rate_limited", "message": "Too many requests, slow down."}},
            )
        bucket.append(now)
        return await call_next(request)
