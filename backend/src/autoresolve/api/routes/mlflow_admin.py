"""Admin MLflow registry routes."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from autoresolve.api.deps import get_container, require_role
from autoresolve.api.schemas.mlflow import (
    ModelVersionListResponse,
    ModelVersionResponse,
    PromoteModelRequest,
    RegisterModelRequest,
)
from autoresolve.application.services.mlflow_registry import MlflowRegistryService

router = APIRouter(prefix="/admin/mlflow", tags=["mlflow"])


def get_mlflow_registry(request: Request) -> MlflowRegistryService:
    return get_container(request).mlflow_registry


@router.get("/models", response_model=ModelVersionListResponse)
async def list_model_versions(
    actor: Annotated[dict[str, object], Depends(require_role("admin"))],
    service: MlflowRegistryService = Depends(get_mlflow_registry),
    name: str | None = Query(default=None),
) -> ModelVersionListResponse:
    rows = await service.list_versions(actor=actor, name=name)
    return ModelVersionListResponse(items=[ModelVersionResponse.model_validate(r) for r in rows])


@router.post("/models/register", response_model=ModelVersionResponse, status_code=201)
async def register_model_version(
    body: RegisterModelRequest,
    actor: Annotated[dict[str, object], Depends(require_role("admin"))],
    service: MlflowRegistryService = Depends(get_mlflow_registry),
) -> ModelVersionResponse:
    row = await service.register(
        actor=actor,
        version_label=body.version_label,
        name=body.name,
        source_run_id=body.source_run_id,
        description=body.description,
        tags=body.tags,
    )
    return ModelVersionResponse.model_validate(row)


@router.post("/models/promote", response_model=ModelVersionResponse)
async def promote_model_version(
    body: PromoteModelRequest,
    actor: Annotated[dict[str, object], Depends(require_role("admin"))],
    service: MlflowRegistryService = Depends(get_mlflow_registry),
) -> ModelVersionResponse:
    row = await service.promote(
        actor=actor,
        version=body.version,
        stage=body.stage,
        name=body.name,
        archive_existing=body.archive_existing,
    )
    return ModelVersionResponse.model_validate(row)
