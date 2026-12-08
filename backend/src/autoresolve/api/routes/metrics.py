"""Prometheus scrape endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Response

from autoresolve.core.metrics import render_metrics

router = APIRouter(tags=["metrics"])


@router.get("/metrics")
async def prometheus_metrics() -> Response:
    """Prometheus text exposition for dashboards / Alertmanager hooks."""

    payload, content_type = render_metrics()
    return Response(content=payload, media_type=content_type)
