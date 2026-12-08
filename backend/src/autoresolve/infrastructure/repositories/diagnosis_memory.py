"""In-memory diagnosis repository for local/dev/tests."""

from __future__ import annotations

import asyncio
from copy import deepcopy
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4


def _now() -> str:
    return datetime.now(tz=UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class InMemoryDiagnosisRepository:
    """Async DiagnosisRepository backed by process memory."""

    def __init__(self) -> None:
        self._rows: dict[str, dict[str, Any]] = {}
        self._lock = asyncio.Lock()

    async def create_request(self, payload: dict[str, object]) -> str:
        async with self._lock:
            idem = payload.get("idempotency_key")
            incident_id = str(payload["incident_id"])
            if idem:
                for row in self._rows.values():
                    if row["incident_id"] == incident_id and row.get("idempotency_key") == idem:
                        return str(row["diagnosis_id"])
            diagnosis_id = str(payload.get("diagnosis_id") or uuid4())
            now = _now()
            row = {
                "diagnosis_id": diagnosis_id,
                "incident_id": incident_id,
                "status": "queued",
                "idempotency_key": idem,
                "service_id": payload["service_id"],
                "environment": payload["environment"],
                "title": payload.get("title"),
                "summary": payload.get("summary"),
                "severity": payload.get("severity"),
                "signal_summaries": payload.get("signal_summaries") or [],
                "result_payload": None,
                "error_code": None,
                "error_message": None,
                "model_version": None,
                "prompt_version": None,
                "retriever_version": None,
                "mlflow_run_id": None,
                "created_at": now,
                "updated_at": now,
                "started_at": None,
                "completed_at": None,
            }
            self._rows[diagnosis_id] = row
            return diagnosis_id

    async def get(self, diagnosis_id: str) -> dict[str, object] | None:
        async with self._lock:
            row = self._rows.get(diagnosis_id)
            return deepcopy(row) if row else None

    async def update_result(self, diagnosis_id: str, payload: dict[str, object]) -> None:
        async with self._lock:
            row = self._rows.get(diagnosis_id)
            if row is None:
                raise KeyError(diagnosis_id)
            now = _now()
            row["updated_at"] = now
            if "status" in payload:
                row["status"] = payload["status"]
            if payload.get("status") == "running" and not row.get("started_at"):
                row["started_at"] = now
            if payload.get("status") in {"succeeded", "failed"}:
                row["completed_at"] = now
                row["result_payload"] = payload.get("result_payload", payload)
            for key in (
                "error_code",
                "error_message",
                "model_version",
                "prompt_version",
                "retriever_version",
                "mlflow_run_id",
                "result_payload",
            ):
                if key in payload:
                    row[key] = payload[key]

    async def list_for_incident(
        self, incident_id: str, *, limit: int = 20
    ) -> list[dict[str, object]]:
        async with self._lock:
            rows = [deepcopy(r) for r in self._rows.values() if r["incident_id"] == incident_id]
            rows.sort(key=lambda r: str(r.get("created_at") or ""), reverse=True)
            return rows[:limit]

    def api_view(self, row: dict[str, Any]) -> dict[str, Any]:
        """Flatten result_payload into API response."""

        base = {k: v for k, v in row.items() if k != "result_payload"}
        result = row.get("result_payload")
        if isinstance(result, dict):
            merged = {**result, **base}
            merged["status"] = row["status"]
            merged["diagnosis_id"] = row["diagnosis_id"]
            merged["incident_id"] = row["incident_id"]
            return merged
        return base
