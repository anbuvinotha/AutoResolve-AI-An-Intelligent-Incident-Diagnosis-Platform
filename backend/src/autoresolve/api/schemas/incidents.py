"""API Pydantic schemas for incidents and diagnoses."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ErrorEnvelope(BaseModel):
    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)
    request_id: str | None = None


class IncidentSummary(BaseModel):
    incident_id: str
    service_id: str
    environment: str
    severity: str | None = None
    status: str | None = None
    title: str | None = None
    summary: str | None = None
    started_at: str | None = None
    signal_summaries: list[str] = Field(default_factory=list)

    model_config = {"extra": "allow"}


class IncidentListResponse(BaseModel):
    items: list[IncidentSummary]
    limit: int
    offset: int


class DiagnosisAccepted(BaseModel):
    diagnosis_id: str
    incident_id: str
    status: str


class DiagnosisResponse(BaseModel):
    """Async diagnosis status/result (architecture §5.1 fields when succeeded)."""

    diagnosis_id: str
    incident_id: str
    status: str
    root_cause_hypothesis: str | None = None
    confidence: float | None = None
    evidence: list[dict[str, Any]] = Field(default_factory=list)
    similar_incidents: list[dict[str, Any]] = Field(default_factory=list)
    recommended_actions: list[str] = Field(default_factory=list)
    model_version: str | None = None
    prompt_version: str | None = None
    retriever_version: str | None = None
    mlflow_run_id: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    created_at: str | None = None
    started_at: str | None = None
    completed_at: str | None = None
    generated_at: str | None = None

    model_config = {"extra": "allow"}


class DiagnosisListResponse(BaseModel):
    items: list[DiagnosisResponse]
