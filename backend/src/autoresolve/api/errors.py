"""HTTP exception handlers mapping domain errors to ErrorEnvelope."""

from __future__ import annotations

from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from autoresolve.core.errors import (
    AutoResolveError,
    DependencyUnavailableError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    ValidationError,
)


def _request_id(request: Request) -> str:
    existing = request.headers.get("x-request-id")
    if existing:
        return existing
    rid = getattr(request.state, "request_id", None)
    if isinstance(rid, str) and rid:
        return rid
    return str(uuid4())


def _envelope(
    *,
    code: str,
    message: str,
    request_id: str,
    details: dict[str, object] | None = None,
) -> dict[str, object]:
    return {
        "code": code,
        "message": message,
        "details": details or {},
        "request_id": request_id,
    }


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(NotFoundError)
    async def not_found_handler(request: Request, exc: NotFoundError) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content=_envelope(code=exc.code, message=exc.message, request_id=_request_id(request)),
        )

    @app.exception_handler(ValidationError)
    async def validation_handler(request: Request, exc: ValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=400,
            content=_envelope(code=exc.code, message=exc.message, request_id=_request_id(request)),
        )

    @app.exception_handler(UnauthorizedError)
    async def unauthorized_handler(request: Request, exc: UnauthorizedError) -> JSONResponse:
        return JSONResponse(
            status_code=401,
            content=_envelope(code=exc.code, message=exc.message, request_id=_request_id(request)),
        )

    @app.exception_handler(ForbiddenError)
    async def forbidden_handler(request: Request, exc: ForbiddenError) -> JSONResponse:
        return JSONResponse(
            status_code=403,
            content=_envelope(code=exc.code, message=exc.message, request_id=_request_id(request)),
        )

    @app.exception_handler(DependencyUnavailableError)
    async def dependency_handler(request: Request, exc: DependencyUnavailableError) -> JSONResponse:
        return JSONResponse(
            status_code=503,
            content=_envelope(code=exc.code, message=exc.message, request_id=_request_id(request)),
        )

    @app.exception_handler(AutoResolveError)
    async def app_error_handler(request: Request, exc: AutoResolveError) -> JSONResponse:
        return JSONResponse(
            status_code=400,
            content=_envelope(code=exc.code, message=exc.message, request_id=_request_id(request)),
        )

    @app.exception_handler(RequestValidationError)
    async def pydantic_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=_envelope(
                code="validation_error",
                message="Request validation failed",
                request_id=_request_id(request),
                details={"errors": exc.errors()},
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_envelope(
                code="http_error",
                message=str(exc.detail),
                request_id=_request_id(request),
            ),
        )
