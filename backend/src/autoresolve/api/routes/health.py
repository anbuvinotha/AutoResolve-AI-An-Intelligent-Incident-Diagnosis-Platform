"""Liveness and readiness endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Standard health payload."""

    status: str = Field(description="Health status indicator")
    service: str = Field(default="autoresolve-api")
    detail: str | None = None
    checks: dict[str, Any] | None = None


@router.get("/health/live", response_model=HealthResponse)
async def liveness() -> HealthResponse:
    """Process liveness probe — no dependency checks."""

    return HealthResponse(status="ok")


@router.get("/health/ready", response_model=HealthResponse)
async def readiness(request: Request) -> HealthResponse:
    """Readiness probe — container, optional Postgres, optional Databricks config."""

    container = getattr(request.app.state, "container", None)
    if container is None:
        return HealthResponse(status="not_ready", detail="container missing")

    checks: dict[str, Any] = {"container": "ok"}
    settings = getattr(container, "settings", None)

    engine = getattr(container, "engine", None)
    if engine is not None:
        try:
            from sqlalchemy import text

            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            checks["database"] = "ok"
        except Exception as exc:
            checks["database"] = f"error: {exc}"
            return HealthResponse(
                status="not_ready",
                detail=f"database: {exc}",
                checks=checks,
            )
    else:
        checks["database"] = "skipped"

    # Optional soft check: Databricks credentials present when ping enabled.
    ping_dbx = bool(getattr(settings, "health_check_databricks", False)) if settings else False
    if ping_dbx and settings is not None:
        host = getattr(settings, "databricks_host", None)
        token = getattr(settings, "databricks_token", None)
        if host and token:
            checks["databricks"] = "configured"
        else:
            checks["databricks"] = "missing_credentials"
            return HealthResponse(
                status="not_ready",
                detail="databricks credentials missing",
                checks=checks,
            )
    else:
        checks["databricks"] = "skipped"

    return HealthResponse(status="ok", checks=checks)
