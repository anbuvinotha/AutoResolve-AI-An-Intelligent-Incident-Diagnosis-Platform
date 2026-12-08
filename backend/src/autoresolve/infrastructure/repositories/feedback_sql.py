"""SQLAlchemy feedback repository."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from autoresolve.infrastructure.db.models_feedback import FeedbackRecord


class SqlAlchemyFeedbackRepository:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def create(self, payload: dict[str, object]) -> str:
        async with self._session_factory() as session:
            feedback_id = str(payload.get("feedback_id") or uuid4())
            row = FeedbackRecord(
                id=feedback_id,
                incident_id=str(payload["incident_id"]),
                diagnosis_id=str(payload["diagnosis_id"]),
                user_id=str(payload["user_id"]),
                rating=str(payload["rating"]),
                corrected_root_cause=(
                    str(payload["corrected_root_cause"])
                    if payload.get("corrected_root_cause")
                    else None
                ),
                notes=str(payload["notes"]) if payload.get("notes") else None,
                service_id=str(payload["service_id"]) if payload.get("service_id") else None,
                environment=str(payload["environment"]) if payload.get("environment") else None,
            )
            session.add(row)
            await session.commit()
            return feedback_id

    async def get(self, feedback_id: str) -> dict[str, object] | None:
        async with self._session_factory() as session:
            row = await session.get(FeedbackRecord, feedback_id)
            return row.to_dict() if row else None

    async def list_feedback(
        self,
        *,
        incident_id: str | None = None,
        diagnosis_id: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, object]]:
        async with self._session_factory() as session:
            stmt = select(FeedbackRecord).order_by(FeedbackRecord.created_at.desc()).limit(limit)
            if incident_id:
                stmt = stmt.where(FeedbackRecord.incident_id == incident_id)
            if diagnosis_id:
                stmt = stmt.where(FeedbackRecord.diagnosis_id == diagnosis_id)
            rows = (await session.scalars(stmt)).all()
            return [r.to_dict() for r in rows]

    async def list_unsynced(self, *, limit: int = 500) -> list[dict[str, object]]:
        async with self._session_factory() as session:
            stmt = (
                select(FeedbackRecord)
                .where(FeedbackRecord.synced_at.is_(None))
                .order_by(FeedbackRecord.created_at.asc())
                .limit(limit)
            )
            rows = (await session.scalars(stmt)).all()
            return [r.to_dict() for r in rows]

    async def mark_synced(
        self, feedback_ids: list[str], *, synced_at: datetime | None = None
    ) -> int:
        stamp = synced_at or datetime.now(tz=UTC)
        async with self._session_factory() as session:
            count = 0
            for fid in feedback_ids:
                row = await session.get(FeedbackRecord, fid)
                if row is None:
                    continue
                row.synced_at = stamp
                count += 1
            await session.commit()
            return count
