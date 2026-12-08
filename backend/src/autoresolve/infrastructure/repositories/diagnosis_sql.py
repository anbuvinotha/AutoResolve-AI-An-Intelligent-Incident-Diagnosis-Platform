"""SQLAlchemy diagnosis repository."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from autoresolve.infrastructure.db.base import utc_now
from autoresolve.infrastructure.db.models import DiagnosisRecord


class SqlAlchemyDiagnosisRepository:
    """Postgres/SQLite DiagnosisRepository implementation."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def create_request(self, payload: dict[str, object]) -> str:
        async with self._session_factory() as session:
            idem = payload.get("idempotency_key")
            incident_id = str(payload["incident_id"])
            if idem:
                existing = await session.scalar(
                    select(DiagnosisRecord).where(
                        DiagnosisRecord.incident_id == incident_id,
                        DiagnosisRecord.idempotency_key == str(idem),
                    )
                )
                if existing is not None:
                    return existing.id

            diagnosis_id = str(payload.get("diagnosis_id") or uuid4())
            row = DiagnosisRecord(
                id=diagnosis_id,
                incident_id=incident_id,
                status="queued",
                idempotency_key=str(idem) if idem else None,
                service_id=str(payload["service_id"]),
                environment=str(payload["environment"]),
                title=str(payload["title"]) if payload.get("title") else None,
                summary=str(payload["summary"]) if payload.get("summary") else None,
                severity=str(payload["severity"]) if payload.get("severity") else None,
            )
            session.add(row)
            await session.commit()
            return diagnosis_id

    async def get(self, diagnosis_id: str) -> dict[str, object] | None:
        async with self._session_factory() as session:
            row = await session.get(DiagnosisRecord, diagnosis_id)
            return row.to_dict() if row else None

    async def update_result(self, diagnosis_id: str, payload: dict[str, object]) -> None:
        async with self._session_factory() as session:
            row = await session.get(DiagnosisRecord, diagnosis_id)
            if row is None:
                raise KeyError(diagnosis_id)
            now = utc_now()
            row.updated_at = now
            status = payload.get("status")
            if isinstance(status, str):
                row.status = status
                if status == "running" and row.started_at is None:
                    row.started_at = now
                if status in {"succeeded", "failed"}:
                    row.completed_at = now
            if "result_payload" in payload and isinstance(payload["result_payload"], dict):
                row.result_payload = payload["result_payload"]
            elif status in {"succeeded", "failed"} and "diagnosis_id" in payload:
                row.result_payload = dict(payload)
            for attr in (
                "error_code",
                "error_message",
                "model_version",
                "prompt_version",
                "retriever_version",
                "mlflow_run_id",
            ):
                if attr in payload:
                    setattr(row, attr, payload[attr])
            await session.commit()

    async def list_for_incident(
        self, incident_id: str, *, limit: int = 20
    ) -> list[dict[str, object]]:
        async with self._session_factory() as session:
            stmt = (
                select(DiagnosisRecord)
                .where(DiagnosisRecord.incident_id == incident_id)
                .order_by(DiagnosisRecord.created_at.desc())
                .limit(limit)
            )
            rows = (await session.scalars(stmt)).all()
            return [r.to_dict() for r in rows]

    def api_view(self, row: dict[str, Any]) -> dict[str, Any]:
        return row
