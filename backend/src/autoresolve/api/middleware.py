"""HTTP middleware: request ID, access logs, Prometheus metrics."""

from __future__ import annotations

import time
from collections.abc import Callable
from uuid import uuid4

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from structlog.contextvars import bind_contextvars, clear_contextvars

from autoresolve.core.logging import get_logger
from autoresolve.core.metrics import observe_http

logger = get_logger(__name__)


class ObservabilityMiddleware(BaseHTTPMiddleware):
    """Bind request_id, emit access logs, and record HTTP metrics."""

    def __init__(self, app: Callable, *, metrics_enabled: bool = True) -> None:  # type: ignore[type-arg]
        super().__init__(app)
        self._metrics_enabled = metrics_enabled

    async def dispatch(self, request: Request, call_next):  # type: ignore[no-untyped-def]
        request_id = request.headers.get("x-request-id") or str(uuid4())
        request.state.request_id = request_id
        clear_contextvars()
        bind_contextvars(request_id=request_id)

        started = time.perf_counter()
        status = 500
        try:
            response: Response = await call_next(request)
            status = response.status_code
            response.headers["X-Request-Id"] = request_id
            return response
        finally:
            duration = time.perf_counter() - started
            path = request.url.path
            method = request.method
            if self._metrics_enabled and not path.startswith("/metrics"):
                observe_http(
                    method=method,
                    path=path,
                    status=status,
                    duration_seconds=duration,
                )
            # Skip noisy health probes at DEBUG; always log others at INFO.
            if path.startswith("/health/") or path == "/metrics":
                logger.debug(
                    "http_request",
                    method=method,
                    path=path,
                    status=status,
                    duration_ms=round(duration * 1000, 2),
                )
            else:
                logger.info(
                    "http_request",
                    method=method,
                    path=path,
                    status=status,
                    duration_ms=round(duration * 1000, 2),
                )
            clear_contextvars()
