"""Incident and diagnosis HTTP routes (JWT RBAC)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Header, Response, status

from autoresolve.api.deps import (
    get_diagnosis_orchestrator,
    get_incident_service,
    require_role,
)
from autoresolve.api.schemas import (
    DiagnosisAccepted,
    DiagnosisListResponse,
    DiagnosisResponse,
    IncidentListResponse,
    IncidentSummary,
)
from autoresolve.application.services.incidents import DiagnosisOrchestrator, IncidentService

router = APIRouter(prefix="/incidents", tags=["incidents"])


def _as_incident(row: dict[str, object]) -> IncidentSummary:
    signals = row.get("signal_summaries")
    return IncidentSummary(
        incident_id=str(row["incident_id"]),
        service_id=str(row.get("service_id") or ""),
        environment=str(row.get("environment") or ""),
        severity=str(row["severity"]) if row.get("severity") else None,
        status=str(row["status"]) if row.get("status") else None,
        title=str(row["title"]) if row.get("title") else None,
        summary=str(row["summary"]) if row.get("summary") else None,
        started_at=str(row["started_at"]) if row.get("started_at") else None,
        signal_summaries=[str(s) for s in signals] if isinstance(signals, list) else [],
    )


def _as_diagnosis(row: dict[str, object]) -> DiagnosisResponse:
    evidence = row.get("evidence")
    similar = row.get("similar_incidents")
    actions = row.get("recommended_actions")
    return DiagnosisResponse(
        diagnosis_id=str(row["diagnosis_id"]),
        incident_id=str(row["incident_id"]),
        status=str(row.get("status") or "queued"),
        root_cause_hypothesis=(
            str(row["root_cause_hypothesis"]) if row.get("root_cause_hypothesis") else None
        ),
        confidence=(float(str(row["confidence"])) if row.get("confidence") is not None else None),
        evidence=list(evidence) if isinstance(evidence, list) else [],
        similar_incidents=list(similar) if isinstance(similar, list) else [],
        recommended_actions=[str(a) for a in actions] if isinstance(actions, list) else [],
        model_version=str(row["model_version"]) if row.get("model_version") else None,
        prompt_version=str(row["prompt_version"]) if row.get("prompt_version") else None,
        retriever_version=str(row["retriever_version"]) if row.get("retriever_version") else None,
        mlflow_run_id=str(row["mlflow_run_id"]) if row.get("mlflow_run_id") else None,
        error_code=str(row["error_code"]) if row.get("error_code") else None,
        error_message=str(row["error_message"]) if row.get("error_message") else None,
        created_at=str(row["created_at"]) if row.get("created_at") else None,
        started_at=str(row["started_at"]) if row.get("started_at") else None,
        completed_at=str(row["completed_at"]) if row.get("completed_at") else None,
        generated_at=str(row["generated_at"]) if row.get("generated_at") else None,
    )


@router.get("", response_model=IncidentListResponse)
async def list_incidents(
    _user: Annotated[dict[str, object], Depends(require_role("viewer"))],
    limit: int = 50,
    offset: int = 0,
    service: IncidentService = Depends(get_incident_service),
) -> IncidentListResponse:
    rows = await service.list_incidents(limit=limit, offset=offset)
    return IncidentListResponse(
        items=[_as_incident(r) for r in rows],
        limit=limit,
        offset=offset,
    )


@router.get("/{incident_id}", response_model=IncidentSummary)
async def get_incident(
    incident_id: str,
    _user: Annotated[dict[str, object], Depends(require_role("viewer"))],
    service: IncidentService = Depends(get_incident_service),
) -> IncidentSummary:
    return _as_incident(await service.get_incident(incident_id))


@router.post(
    "/{incident_id}/diagnosis",
    response_model=DiagnosisAccepted,
    status_code=status.HTTP_202_ACCEPTED,
)
async def queue_diagnosis(
    incident_id: str,
    response: Response,
    _user: Annotated[dict[str, object], Depends(require_role("engineer"))],
    orchestrator: DiagnosisOrchestrator = Depends(get_diagnosis_orchestrator),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> DiagnosisAccepted:
    result = await orchestrator.queue_diagnosis(incident_id, idempotency_key=idempotency_key)
    response.status_code = status.HTTP_202_ACCEPTED
    return DiagnosisAccepted(
        diagnosis_id=str(result["diagnosis_id"]),
        incident_id=str(result["incident_id"]),
        status=str(result["status"]),
    )


@router.get("/{incident_id}/diagnosis", response_model=DiagnosisListResponse)
async def list_diagnoses(
    incident_id: str,
    _user: Annotated[dict[str, object], Depends(require_role("viewer"))],
    limit: int = 20,
    orchestrator: DiagnosisOrchestrator = Depends(get_diagnosis_orchestrator),
) -> DiagnosisListResponse:
    rows = await orchestrator.list_diagnoses(incident_id, limit=limit)
    return DiagnosisListResponse(items=[_as_diagnosis(r) for r in rows])


@router.get("/{incident_id}/diagnosis/{diagnosis_id}", response_model=DiagnosisResponse)
async def get_diagnosis(
    incident_id: str,
    diagnosis_id: str,
    _user: Annotated[dict[str, object], Depends(require_role("viewer"))],
    orchestrator: DiagnosisOrchestrator = Depends(get_diagnosis_orchestrator),
) -> DiagnosisResponse:
    return _as_diagnosis(await orchestrator.get_diagnosis(incident_id, diagnosis_id))
