"""Feedback HTTP routes."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from autoresolve.api.deps import get_container, require_role
from autoresolve.api.schemas.feedback import (
    FeedbackCreateRequest,
    FeedbackListResponse,
    FeedbackResponse,
    MarkSyncedRequest,
    MarkSyncedResponse,
)
from autoresolve.application.services.feedback import FeedbackService

router = APIRouter(prefix="/feedback", tags=["feedback"])


def get_feedback_service(request: Request) -> FeedbackService:
    return get_container(request).feedback_service


@router.post("", response_model=FeedbackResponse, status_code=201)
async def submit_feedback(
    body: FeedbackCreateRequest,
    actor: Annotated[dict[str, object], Depends(require_role("engineer"))],
    service: FeedbackService = Depends(get_feedback_service),
) -> FeedbackResponse:
    row = await service.submit(
        actor=actor,
        incident_id=body.incident_id,
        diagnosis_id=body.diagnosis_id,
        rating=body.rating,
        corrected_root_cause=body.corrected_root_cause,
        notes=body.notes,
    )
    return FeedbackResponse.model_validate(row)


@router.get("", response_model=FeedbackListResponse)
async def list_feedback(
    actor: Annotated[dict[str, object], Depends(require_role("viewer"))],
    service: FeedbackService = Depends(get_feedback_service),
    incident_id: str | None = Query(default=None),
    diagnosis_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
) -> FeedbackListResponse:
    rows = await service.list_feedback(
        actor=actor,
        incident_id=incident_id,
        diagnosis_id=diagnosis_id,
        limit=limit,
    )
    return FeedbackListResponse(items=[FeedbackResponse.model_validate(r) for r in rows])


@router.get("/unsynced", response_model=FeedbackListResponse)
async def list_unsynced_feedback(
    actor: Annotated[dict[str, object], Depends(require_role("admin"))],
    service: FeedbackService = Depends(get_feedback_service),
    limit: int = Query(default=500, ge=1, le=2000),
) -> FeedbackListResponse:
    rows = await service.export_unsynced(actor=actor, limit=limit)
    return FeedbackListResponse(items=[FeedbackResponse.model_validate(r) for r in rows])


@router.post("/mark-synced", response_model=MarkSyncedResponse)
async def mark_feedback_synced(
    body: MarkSyncedRequest,
    actor: Annotated[dict[str, object], Depends(require_role("admin"))],
    service: FeedbackService = Depends(get_feedback_service),
) -> MarkSyncedResponse:
    result = await service.mark_synced(actor=actor, feedback_ids=body.feedback_ids)
    return MarkSyncedResponse.model_validate(result)
