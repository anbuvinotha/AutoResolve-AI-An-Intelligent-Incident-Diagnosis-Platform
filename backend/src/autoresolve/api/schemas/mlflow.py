"""MLflow admin schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class RegisterModelRequest(BaseModel):
    version_label: str = Field(min_length=1, description="Human label e.g. diagnosis-prompt-v2")
    name: str | None = Field(default=None, description="Registered model name override")
    source_run_id: str | None = None
    description: str | None = None
    tags: dict[str, str] | None = None


class PromoteModelRequest(BaseModel):
    version: str = Field(min_length=1)
    stage: str = Field(description="None | Staging | Production | Archived")
    name: str | None = None
    archive_existing: bool = True


class ModelVersionResponse(BaseModel):
    name: str
    version: str
    version_label: str | None = None
    current_stage: str | None = None
    source_run_id: str | None = None
    tags: dict[str, str] | None = None
    description: str | None = None
    created_at: str | None = None
    updated_at: str | None = None

    model_config = {"extra": "allow"}


class ModelVersionListResponse(BaseModel):
    items: list[ModelVersionResponse]
