"""Feedback API schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class FeedbackCreateRequest(BaseModel):
    incident_id: str = Field(min_length=1)
    diagnosis_id: str = Field(min_length=1)
    rating: str = Field(description="agree | disagree | partial")
    corrected_root_cause: str | None = None
    notes: str | None = None


class FeedbackResponse(BaseModel):
    feedback_id: str
    incident_id: str
    diagnosis_id: str
    user_id: str
    rating: str
    corrected_root_cause: str | None = None
    notes: str | None = None
    service_id: str | None = None
    environment: str | None = None
    synced_at: str | None = None
    created_at: str | None = None

    model_config = {"extra": "allow"}


class FeedbackListResponse(BaseModel):
    items: list[FeedbackResponse]


class MarkSyncedRequest(BaseModel):
    feedback_ids: list[str] = Field(min_length=1)


class MarkSyncedResponse(BaseModel):
    marked: int
