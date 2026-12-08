"""ORM model for engineer feedback (API SoR — ADR-002)."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from autoresolve.infrastructure.db.base import Base, TimestampMixin


class FeedbackRecord(Base, TimestampMixin):
    __tablename__ = "feedback"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    incident_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    diagnosis_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    rating: Mapped[str] = mapped_column(String(32), nullable=False)
    corrected_root_cause: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    service_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    environment: Mapped[str | None] = mapped_column(String(64), nullable=True)
    synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def to_dict(self) -> dict[str, Any]:
        return {
            "feedback_id": self.id,
            "incident_id": self.incident_id,
            "diagnosis_id": self.diagnosis_id,
            "user_id": self.user_id,
            "rating": self.rating,
            "corrected_root_cause": self.corrected_root_cause,
            "notes": self.notes,
            "service_id": self.service_id,
            "environment": self.environment,
            "synced_at": self.synced_at.isoformat() if self.synced_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
