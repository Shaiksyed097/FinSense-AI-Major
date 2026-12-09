"""Request correlation and security response headers."""

from time import perf_counter
from uuid import uuid4

from starlette.middleware.base import BaseHTTPMiddleware


class RequestTrackingMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request, call_next):

        request.state.request_id = str(uuid4())

        started = perf_counter()

        response = await call_next(request)

        elapsed = perf_counter() - started

        response.headers["X-Request-ID"] = (
            request.state.request_id
        )

        response.headers["X-Process-Time"] = (
            f"{elapsed:.6f}"
        )

        response.headers["X-Content-Type-Options"] = "nosniff"

        response.headers["X-Frame-Options"] = "DENY"

        response.headers["Referrer-Policy"] = "no-referrer"

        response.headers["Cache-Control"] = "no-store"

        return response
