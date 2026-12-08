"""Application services for incident browsing and async diagnosis enqueue."""

from __future__ import annotations

import logging
from typing import Any, Protocol

from autoresolve.core.errors import NotFoundError, ValidationError
from autoresolve.domain.entities import DiagnosisIncidentInput
from autoresolve.domain.ports import DiagnosisRepository, IncidentReadPort

logger = logging.getLogger(__name__)


class DiagnosisRunner(Protocol):
    async def diagnose(self, incident: DiagnosisIncidentInput) -> dict[str, Any]: ...


class DiagnosisEnqueuePort(Protocol):
    def enqueue(self, diagnosis_id: str) -> None: ...


class IncidentService:
    """Read incidents from Gold (or offline seed)."""

    def __init__(self, reader: IncidentReadPort) -> None:
        self._reader = reader

    async def list_incidents(self, *, limit: int = 50, offset: int = 0) -> list[dict[str, object]]:
        if limit <= 0 or limit > 200:
            raise ValidationError("limit must be between 1 and 200")
        if offset < 0:
            raise ValidationError("offset must be >= 0")
        return await self._reader.list_incidents(limit=limit, offset=offset)

    async def get_incident(self, incident_id: str) -> dict[str, object]:
        if not incident_id.strip():
            raise ValidationError("incident_id is required")
        row = await self._reader.get_by_id(incident_id)
        if row is None:
            raise NotFoundError(f"incident {incident_id} not found")
        return row


class DiagnosisOrchestrator:
    """Queue and poll diagnoses (ADR-006)."""

    def __init__(
        self,
        *,
        incidents: IncidentService,
        repository: DiagnosisRepository,
        enqueue: DiagnosisEnqueuePort,
    ) -> None:
        self._incidents = incidents
        self._repo = repository
        self._enqueue = enqueue

    async def queue_diagnosis(
        self,
        incident_id: str,
        *,
        idempotency_key: str | None = None,
    ) -> dict[str, object]:
        incident = await self._incidents.get_incident(incident_id)
        payload: dict[str, object] = {
            "incident_id": incident_id,
            "service_id": incident.get("service_id") or "unknown",
            "environment": incident.get("environment") or "unknown",
            "title": incident.get("title"),
            "summary": incident.get("summary"),
            "severity": incident.get("severity"),
            "idempotency_key": idempotency_key,
        }
        signals = incident.get("signal_summaries")
        if isinstance(signals, list):
            payload["signal_summaries"] = signals
        diagnosis_id = await self._repo.create_request(payload)
        existing = await self._repo.get(diagnosis_id)
        status = str((existing or {}).get("status") or "queued")
        # Only enqueue newly queued work (idempotent replay may already be terminal).
        if status == "queued":
            self._enqueue.enqueue(diagnosis_id)
            logger.info(
                "diagnosis_queued incident_id=%s diagnosis_id=%s",
                incident_id,
                diagnosis_id,
            )
        return {
            "diagnosis_id": diagnosis_id,
            "incident_id": incident_id,
            "status": status,
        }

    async def get_diagnosis(self, incident_id: str, diagnosis_id: str) -> dict[str, object]:
        row = await self._repo.get(diagnosis_id)
        if row is None or str(row.get("incident_id")) != incident_id:
            raise NotFoundError(f"diagnosis {diagnosis_id} not found for incident {incident_id}")
        return self._flatten(row)

    async def list_diagnoses(self, incident_id: str, *, limit: int = 20) -> list[dict[str, object]]:
        await self._incidents.get_incident(incident_id)
        list_fn = getattr(self._repo, "list_for_incident", None)
        if list_fn is None:
            raise ValidationError("diagnosis repository cannot list by incident")
        rows = await list_fn(incident_id, limit=limit)
        return [self._flatten(r) for r in rows]

    def _flatten(self, row: dict[str, object]) -> dict[str, object]:
        api_view = getattr(self._repo, "api_view", None)
        if callable(api_view):
            return api_view(row)  # type: ignore[no-any-return]
        result = row.get("result_payload")
        if isinstance(result, dict):
            merged = {**result, **row}
            merged["status"] = row.get("status")
            merged.pop("result_payload", None)
            return merged
        return row
