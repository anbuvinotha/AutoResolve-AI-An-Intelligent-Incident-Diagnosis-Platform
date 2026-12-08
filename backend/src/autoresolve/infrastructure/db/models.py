"""ORM model for diagnosis requests/results (API SoR — ADR-005)."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import DateTime, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from autoresolve.infrastructure.db.base import Base, TimestampMixin, utc_now

# JSONB on Postgres; portable JSON elsewhere (SQLite tests).
JsonType = JSON().with_variant(JSONB(), "postgresql")


class DiagnosisRecord(Base, TimestampMixin):
    """Single-table ledger for async diagnosis lifecycle."""

    __tablename__ = "diagnosis_requests"
    __table_args__ = (
        UniqueConstraint("incident_id", "idempotency_key", name="uq_diagnosis_idempotency"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    incident_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="queued")
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)

    service_id: Mapped[str] = mapped_column(String(128), nullable=False)
    environment: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    severity: Mapped[str | None] = mapped_column(String(32), nullable=True)

    result_payload: Mapped[dict[str, Any] | None] = mapped_column(JsonType, nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    model_version: Mapped[str | None] = mapped_column(String(128), nullable=True)
    prompt_version: Mapped[str | None] = mapped_column(String(128), nullable=True)
    retriever_version: Mapped[str | None] = mapped_column(String(128), nullable=True)
    mlflow_run_id: Mapped[str | None] = mapped_column(String(128), nullable=True)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def to_dict(self) -> dict[str, Any]:
        base: dict[str, Any] = {
            "diagnosis_id": self.id,
            "incident_id": self.incident_id,
            "status": self.status,
            "idempotency_key": self.idempotency_key,
            "service_id": self.service_id,
            "environment": self.environment,
            "title": self.title,
            "summary": self.summary,
            "severity": self.severity,
            "error_code": self.error_code,
            "error_message": self.error_message,
            "model_version": self.model_version,
            "prompt_version": self.prompt_version,
            "retriever_version": self.retriever_version,
            "mlflow_run_id": self.mlflow_run_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }
        if self.result_payload:
            # Merge result fields for API consumers while keeping status authoritative.
            merged = {**self.result_payload, **base}
            merged["status"] = self.status
            merged["diagnosis_id"] = self.id
            merged["incident_id"] = self.incident_id
            return merged
        return base


# Re-export helper for repositories that stamp timestamps.
__all__ = ["DiagnosisRecord", "utc_now"]
