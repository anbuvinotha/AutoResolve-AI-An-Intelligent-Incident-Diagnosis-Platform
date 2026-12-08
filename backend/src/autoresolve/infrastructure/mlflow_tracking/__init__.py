"""MLflow tracking adapters factory."""

from __future__ import annotations

import logging
from typing import Any

from autoresolve.core.config import Settings
from autoresolve.infrastructure.mlflow_tracking.memory import InMemoryMlflowTracker

logger = logging.getLogger(__name__)


def build_mlflow_tracker(settings: Settings) -> Any | None:
    """Return MlflowPort implementation or None when tracking is off."""

    backend = (settings.mlflow_backend or "auto").strip().lower()
    if backend == "off":
        return None
    if backend == "memory":
        return InMemoryMlflowTracker(experiment_name=settings.mlflow_experiment_name)
    if backend == "mlflow":
        return _build_real(settings)
    # auto
    if settings.app_env in {"local", "test"}:
        return InMemoryMlflowTracker(experiment_name=settings.mlflow_experiment_name)
    if settings.mlflow_tracking_uri:
        try:
            return _build_real(settings)
        except Exception as exc:
            logger.warning("mlflow_backend_fallback reason=%s", exc)
            return InMemoryMlflowTracker(experiment_name=settings.mlflow_experiment_name)
    return None


def _build_real(settings: Settings) -> Any:
    from autoresolve.infrastructure.mlflow_tracking.client import MlflowTrackingAdapter

    uri = settings.mlflow_tracking_uri
    if not uri:
        raise RuntimeError("MLFLOW_TRACKING_URI required when MLFLOW_BACKEND=mlflow")
    return MlflowTrackingAdapter(
        tracking_uri=uri,
        experiment_name=settings.mlflow_experiment_name,
        registered_model_name=settings.mlflow_registered_model,
    )


__all__ = ["InMemoryMlflowTracker", "build_mlflow_tracker"]
