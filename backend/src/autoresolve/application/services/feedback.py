"""Feedback application service."""

from __future__ import annotations

import logging
from typing import Any, Protocol

from autoresolve.application.services.incidents import IncidentService
from autoresolve.core.errors import ForbiddenError, NotFoundError, ValidationError
from autoresolve.domain.auth import role_at_least
from autoresolve.domain.ports import DiagnosisRepository

logger = logging.getLogger(__name__)

ALLOWED_RATINGS = frozenset({"agree", "disagree", "partial"})


class SupportsFeedbackRepo(Protocol):
    async def create(self, payload: dict[str, object]) -> str: ...
    async def get(self, feedback_id: str) -> dict[str, object] | None: ...
    async def list_feedback(
        self,
        *,
        incident_id: str | None = None,
        diagnosis_id: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, object]]: ...
    async def list_unsynced(self, *, limit: int = 500) -> list[dict[str, object]]: ...
    async def mark_synced(
        self, feedback_ids: list[str], *, synced_at: Any | None = None
    ) -> int: ...


class SupportsAudit(Protocol):
    async def record(self, event: dict[str, object]) -> None: ...


class FeedbackService:
    def __init__(
        self,
        *,
        repository: SupportsFeedbackRepo,
        incidents: IncidentService,
        diagnoses: DiagnosisRepository,
        audit: SupportsAudit,
    ) -> None:
        self._repo = repository
        self._incidents = incidents
        self._diagnoses = diagnoses
        self._audit = audit

    async def submit(
        self,
        *,
        actor: dict[str, object],
        incident_id: str,
        diagnosis_id: str,
        rating: str,
        corrected_root_cause: str | None = None,
        notes: str | None = None,
    ) -> dict[str, object]:
        if not role_at_least(str(actor["role"]), "engineer"):
            raise ForbiddenError("engineer role required to submit feedback")
        normalized = rating.strip().lower()
        if normalized not in ALLOWED_RATINGS:
            raise ValidationError("rating must be agree, disagree, or partial")

        incident = await self._incidents.get_incident(incident_id)
        diagnosis = await self._diagnoses.get(diagnosis_id)
        if diagnosis is None or str(diagnosis.get("incident_id")) != incident_id:
            raise NotFoundError(f"diagnosis {diagnosis_id} not found for incident {incident_id}")

        corrected = (corrected_root_cause or "").strip() or None
        note_text = (notes or "").strip() or None
        if normalized in {"agree", "partial"} and not corrected and not note_text:
            # Allow, but knowledge ingest will skip until a correction exists.
            pass

        feedback_id = await self._repo.create(
            {
                "incident_id": incident_id,
                "diagnosis_id": diagnosis_id,
                "user_id": actor["id"],
                "rating": normalized,
                "corrected_root_cause": corrected,
                "notes": note_text,
                "service_id": incident.get("service_id"),
                "environment": incident.get("environment"),
            }
        )
        await self._audit.record(
            {
                "actor_user_id": actor["id"],
                "action": "feedback.submitted",
                "resource": feedback_id,
                "details": {
                    "incident_id": incident_id,
                    "diagnosis_id": diagnosis_id,
                    "rating": normalized,
                },
            }
        )
        logger.info(
            "feedback_submitted feedback_id=%s incident_id=%s rating=%s",
            feedback_id,
            incident_id,
            normalized,
        )
        row = await self._repo.get(feedback_id)
        assert row is not None
        return row

    async def list_feedback(
        self,
        *,
        actor: dict[str, object],
        incident_id: str | None = None,
        diagnosis_id: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, object]]:
        if not role_at_least(str(actor["role"]), "viewer"):
            raise ForbiddenError("viewer role required")
        if limit <= 0 or limit > 200:
            raise ValidationError("limit must be between 1 and 200")
        return await self._repo.list_feedback(
            incident_id=incident_id,
            diagnosis_id=diagnosis_id,
            limit=limit,
        )

    async def export_unsynced(
        self, *, actor: dict[str, object], limit: int = 500
    ) -> list[dict[str, object]]:
        if not role_at_least(str(actor["role"]), "admin"):
            raise ForbiddenError("admin role required to export unsynced feedback")
        return await self._repo.list_unsynced(limit=limit)

    async def mark_synced(
        self, *, actor: dict[str, object], feedback_ids: list[str]
    ) -> dict[str, object]:
        if not role_at_least(str(actor["role"]), "admin"):
            raise ForbiddenError("admin role required to mark feedback synced")
        if not feedback_ids:
            raise ValidationError("feedback_ids required")
        count = await self._repo.mark_synced(feedback_ids)
        await self._audit.record(
            {
                "actor_user_id": actor["id"],
                "action": "feedback.marked_synced",
                "details": {"count": count},
            }
        )
        return {"marked": count}
