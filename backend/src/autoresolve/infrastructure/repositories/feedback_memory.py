"""In-memory feedback repository."""

from __future__ import annotations

import asyncio
from copy import deepcopy
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4


def _now() -> datetime:
    return datetime.now(tz=UTC)


def _now_iso() -> str:
    return _now().replace(microsecond=0).isoformat().replace("+00:00", "Z")


class InMemoryFeedbackRepository:
    def __init__(self) -> None:
        self._rows: dict[str, dict[str, Any]] = {}
        self._lock = asyncio.Lock()

    async def create(self, payload: dict[str, object]) -> str:
        async with self._lock:
            feedback_id = str(payload.get("feedback_id") or uuid4())
            now = _now_iso()
            self._rows[feedback_id] = {
                "feedback_id": feedback_id,
                "incident_id": str(payload["incident_id"]),
                "diagnosis_id": str(payload["diagnosis_id"]),
                "user_id": str(payload["user_id"]),
                "rating": str(payload["rating"]),
                "corrected_root_cause": payload.get("corrected_root_cause"),
                "notes": payload.get("notes"),
                "service_id": payload.get("service_id"),
                "environment": payload.get("environment"),
                "synced_at": None,
                "created_at": now,
                "updated_at": now,
            }
            return feedback_id

    async def get(self, feedback_id: str) -> dict[str, object] | None:
        async with self._lock:
            row = self._rows.get(feedback_id)
            return deepcopy(row) if row else None

    async def list_feedback(
        self,
        *,
        incident_id: str | None = None,
        diagnosis_id: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, object]]:
        async with self._lock:
            rows = list(self._rows.values())
            if incident_id:
                rows = [r for r in rows if r["incident_id"] == incident_id]
            if diagnosis_id:
                rows = [r for r in rows if r["diagnosis_id"] == diagnosis_id]
            rows.sort(key=lambda r: str(r.get("created_at") or ""), reverse=True)
            return [deepcopy(r) for r in rows[:limit]]

    async def list_unsynced(self, *, limit: int = 500) -> list[dict[str, object]]:
        async with self._lock:
            rows = [r for r in self._rows.values() if r.get("synced_at") is None]
            rows.sort(key=lambda r: str(r.get("created_at") or ""))
            return [deepcopy(r) for r in rows[:limit]]

    async def mark_synced(
        self, feedback_ids: list[str], *, synced_at: datetime | None = None
    ) -> int:
        stamp = (synced_at or _now()).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        async with self._lock:
            count = 0
            for fid in feedback_ids:
                row = self._rows.get(fid)
                if row is None:
                    continue
                row["synced_at"] = stamp
                row["updated_at"] = stamp
                count += 1
            return count
