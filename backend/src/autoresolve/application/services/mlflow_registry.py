"""Prompt/model registration and stage promotion (Phase 18)."""

from __future__ import annotations

import logging
from typing import Protocol

from autoresolve.core.errors import ForbiddenError, NotFoundError, ValidationError
from autoresolve.domain.auth import role_at_least
from autoresolve.infrastructure.mlflow_tracking.memory import ALLOWED_STAGES

logger = logging.getLogger(__name__)


class SupportsMlflowRegistry(Protocol):
    async def register_model_version(
        self,
        *,
        name: str,
        version_label: str,
        source_run_id: str | None = None,
        tags: dict[str, str] | None = None,
        description: str | None = None,
    ) -> dict[str, object]: ...

    async def promote_model_version(
        self,
        *,
        name: str,
        version: str,
        stage: str,
        archive_existing: bool = True,
    ) -> dict[str, object]: ...

    async def list_model_versions(self, name: str | None = None) -> list[dict[str, object]]: ...


class MlflowRegistryService:
    """Admin-facing registration / promotion workflow for diagnosis prompt+model."""

    def __init__(
        self,
        tracker: SupportsMlflowRegistry | None,
        *,
        default_model_name: str = "autoresolve-diagnosis",
    ) -> None:
        self._tracker = tracker
        self._default_model_name = default_model_name

    def _require_tracker(self) -> SupportsMlflowRegistry:
        if self._tracker is None:
            raise ValidationError("MLflow tracking is disabled (MLFLOW_BACKEND=off)")
        return self._tracker

    async def register(
        self,
        *,
        actor: dict[str, object],
        version_label: str,
        name: str | None = None,
        source_run_id: str | None = None,
        description: str | None = None,
        tags: dict[str, str] | None = None,
    ) -> dict[str, object]:
        if not role_at_least(str(actor["role"]), "admin"):
            raise ForbiddenError("admin role required to register model versions")
        label = (version_label or "").strip()
        if not label:
            raise ValidationError("version_label is required")
        tracker = self._require_tracker()
        model_name = (name or self._default_model_name).strip()
        row = await tracker.register_model_version(
            name=model_name,
            version_label=label,
            source_run_id=source_run_id,
            tags=tags,
            description=description,
        )
        logger.info(
            "mlflow_model_registered name=%s version=%s label=%s",
            row.get("name"),
            row.get("version"),
            label,
        )
        return row

    async def promote(
        self,
        *,
        actor: dict[str, object],
        version: str,
        stage: str,
        name: str | None = None,
        archive_existing: bool = True,
    ) -> dict[str, object]:
        if not role_at_least(str(actor["role"]), "admin"):
            raise ForbiddenError("admin role required to promote model versions")
        if stage not in ALLOWED_STAGES:
            raise ValidationError(f"stage must be one of {sorted(ALLOWED_STAGES)}")
        tracker = self._require_tracker()
        model_name = (name or self._default_model_name).strip()
        try:
            row = await tracker.promote_model_version(
                name=model_name,
                version=str(version),
                stage=stage,
                archive_existing=archive_existing,
            )
        except KeyError as exc:
            raise NotFoundError(str(exc)) from exc
        logger.info(
            "mlflow_model_promoted name=%s version=%s stage=%s",
            row.get("name"),
            row.get("version"),
            stage,
        )
        return row

    async def list_versions(
        self,
        *,
        actor: dict[str, object],
        name: str | None = None,
    ) -> list[dict[str, object]]:
        if not role_at_least(str(actor["role"]), "admin"):
            raise ForbiddenError("admin role required to list model versions")
        tracker = self._require_tracker()
        return await tracker.list_model_versions(name or self._default_model_name)
