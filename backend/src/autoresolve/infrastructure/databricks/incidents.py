"""Incident readers — in-memory seed + SQL Warehouse adapter."""

from __future__ import annotations

import logging
from copy import deepcopy
from typing import Any

from autoresolve.core.config import Settings
from autoresolve.core.errors import DependencyUnavailableError
from autoresolve.infrastructure.databricks.warehouse import WarehouseSettings

logger = logging.getLogger(__name__)

SAMPLE_INCIDENTS: list[dict[str, Any]] = [
    {
        "incident_id": "11111111-1111-5111-8111-111111111111",
        "service_id": "checkout",
        "environment": "prod",
        "severity": "critical",
        "status": "open",
        "title": "Elevated checkout error rate",
        "summary": "HTTP 5xx spike correlated with DB timeout alerts after deploy.",
        "started_at": "2026-08-10T08:00:00Z",
        "signal_summaries": ["db timeout", "http 5xx"],
    },
    {
        "incident_id": "22222222-2222-5222-8222-222222222222",
        "service_id": "payments",
        "environment": "prod",
        "severity": "high",
        "status": "mitigating",
        "title": "Payment latency degradation",
        "summary": "p99 latency breached SLO; upstream dependency slow.",
        "started_at": "2026-08-10T09:15:00Z",
        "signal_summaries": ["latency", "dependency"],
    },
]


class InMemoryIncidentReader:
    """Offline IncidentReadPort with seed Gold-like incidents."""

    def __init__(self, incidents: list[dict[str, Any]] | None = None) -> None:
        source = incidents or SAMPLE_INCIDENTS
        self._incidents = {str(i["incident_id"]): deepcopy(i) for i in source}

    async def get_by_id(self, incident_id: str) -> dict[str, object] | None:
        row = self._incidents.get(incident_id)
        return deepcopy(row) if row else None

    async def list_incidents(
        self,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict[str, object]]:
        rows = sorted(
            self._incidents.values(),
            key=lambda r: str(r.get("started_at") or ""),
            reverse=True,
        )
        return [deepcopy(r) for r in rows[offset : offset + limit]]


class WarehouseIncidentReader:
    """Read gold.incident_summary via Databricks SQL Warehouse.

    Requires ``databricks-sql-connector`` at runtime. Falls back is not automatic —
    callers should choose InMemory when warehouse credentials are absent.
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._warehouse = WarehouseSettings.from_app_settings(settings)

    def _query(self, sql: str, params: list[Any] | None = None) -> list[dict[str, Any]]:
        try:
            from databricks import sql as dbsql  # type: ignore[import-not-found]
        except ImportError as exc:
            raise DependencyUnavailableError(
                "databricks-sql-connector not installed",
                code="warehouse_unavailable",
            ) from exc
        kwargs = self._warehouse.connect_kwargs()
        try:
            with dbsql.connect(**kwargs) as conn:
                with conn.cursor() as cursor:
                    cursor.execute(sql, params or [])
                    columns = [d[0] for d in (cursor.description or [])]
                    return [dict(zip(columns, row, strict=False)) for row in cursor.fetchall()]
        except DependencyUnavailableError:
            raise
        except Exception as exc:
            logger.warning("warehouse_query_failed error=%s", exc)
            raise DependencyUnavailableError(
                f"warehouse query failed: {exc}",
                code="warehouse_unavailable",
            ) from exc

    async def get_by_id(self, incident_id: str) -> dict[str, object] | None:
        catalog = self._settings.databricks_catalog
        cols = "incident_id, service_id, environment, severity, status, title, summary, started_at"
        sql = f"""
            SELECT {cols}
            FROM {catalog}.gold.incident_summary
            WHERE incident_id = ?
            LIMIT 1
        """
        rows = self._query(sql, [incident_id])
        return rows[0] if rows else None

    async def list_incidents(
        self,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict[str, object]]:
        catalog = self._settings.databricks_catalog
        cols = "incident_id, service_id, environment, severity, status, title, summary, started_at"
        sql = f"""
            SELECT {cols}
            FROM {catalog}.gold.incident_summary
            ORDER BY started_at DESC
            LIMIT ? OFFSET ?
        """
        return self._query(sql, [limit, offset])


def build_incident_reader(settings: Settings) -> InMemoryIncidentReader | WarehouseIncidentReader:
    backend = (settings.incident_backend or "auto").strip().lower()
    if backend == "memory":
        return InMemoryIncidentReader()
    if backend == "warehouse":
        return WarehouseIncidentReader(settings)
    # auto
    if settings.databricks_host and settings.databricks_token and settings.databricks_warehouse_id:
        try:
            return WarehouseIncidentReader(settings)
        except ValueError:
            return InMemoryIncidentReader()
    return InMemoryIncidentReader()
