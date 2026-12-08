"""Real MLflow tracking adapter (optional dependency)."""

from __future__ import annotations

import asyncio
import logging
from functools import partial
from typing import Any, cast

logger = logging.getLogger(__name__)


class MlflowTrackingAdapter:
    """Wraps the ``mlflow`` Python client for diagnosis runs + Model Registry.

    Import is deferred so the API can run without ``mlflow`` installed when
    ``MLFLOW_BACKEND=memory|off``.
    """

    def __init__(
        self,
        *,
        tracking_uri: str,
        experiment_name: str = "autoresolve-diagnosis",
        registered_model_name: str = "autoresolve-diagnosis",
    ) -> None:
        try:
            import mlflow
            from mlflow.tracking import MlflowClient
        except ImportError as exc:  # pragma: no cover - exercised via factory
            raise RuntimeError(
                "mlflow package required for MLFLOW_BACKEND=mlflow; "
                "pip install 'autoresolve-api[mlflow]'"
            ) from exc

        self._mlflow = mlflow
        self._client = MlflowClient(tracking_uri=tracking_uri)
        mlflow.set_tracking_uri(tracking_uri)
        exp = mlflow.get_experiment_by_name(experiment_name)
        if exp is None:
            self._experiment_id = mlflow.create_experiment(experiment_name)
        else:
            self._experiment_id = exp.experiment_id
        self._experiment_name = experiment_name
        self._registered_model_name = registered_model_name

    async def _to_thread(self, fn: Any, *args: Any, **kwargs: Any) -> Any:
        return await asyncio.to_thread(partial(fn, *args, **kwargs))

    async def start_run(self, tags: dict[str, str]) -> str | None:
        def _start() -> str:
            run = self._mlflow.start_run(
                experiment_id=self._experiment_id,
                tags={str(k): str(v) for k, v in tags.items()},
            )
            return str(run.info.run_id)

        return cast(str | None, await self._to_thread(_start))

    async def log_params(self, run_id: str, params: dict[str, str]) -> None:
        def _log() -> None:
            for key, value in params.items():
                self._client.log_param(run_id, str(key), str(value))

        await self._to_thread(_log)

    async def log_metrics(self, run_id: str, metrics: dict[str, float]) -> None:
        def _log() -> None:
            for key, value in metrics.items():
                self._client.log_metric(run_id, str(key), float(value))

        await self._to_thread(_log)

    async def end_run(self, run_id: str, *, status: str = "FINISHED") -> None:
        def _end() -> None:
            # Prefer active-run end when matching; otherwise set status via client.
            active = self._mlflow.active_run()
            if active is not None and str(active.info.run_id) == run_id:
                self._mlflow.end_run(status=status)
            else:
                self._client.set_terminated(run_id, status=status)

        await self._to_thread(_end)

    async def register_model_version(
        self,
        *,
        name: str,
        version_label: str,
        source_run_id: str | None = None,
        tags: dict[str, str] | None = None,
        description: str | None = None,
    ) -> dict[str, object]:
        model_name = name or self._registered_model_name

        def _register() -> dict[str, object]:
            try:
                self._client.create_registered_model(model_name)
            except Exception as exc:
                # Model already registered is expected on repeat calls.
                logger.debug("create_registered_model skipped: %s", exc)
            source = f"runs:/{source_run_id}/model" if source_run_id else "local://prompt"
            mv = self._client.create_model_version(
                name=model_name,
                source=source,
                run_id=source_run_id,
                description=description or version_label,
                tags={**(tags or {}), "version_label": version_label},
            )
            return {
                "name": model_name,
                "version": str(mv.version),
                "version_label": version_label,
                "current_stage": getattr(mv, "current_stage", None) or "None",
                "source_run_id": source_run_id,
                "tags": dict(tags or {}),
                "description": description,
            }

        return cast(dict[str, object], await self._to_thread(_register))

    async def promote_model_version(
        self,
        *,
        name: str,
        version: str,
        stage: str,
        archive_existing: bool = True,
    ) -> dict[str, object]:
        model_name = name or self._registered_model_name

        def _promote() -> dict[str, object]:
            self._client.transition_model_version_stage(
                name=model_name,
                version=str(version),
                stage=stage,
                archive_existing_versions=archive_existing,
            )
            mv = self._client.get_model_version(model_name, str(version))
            return {
                "name": model_name,
                "version": str(mv.version),
                "version_label": (mv.tags or {}).get("version_label") or str(mv.version),
                "current_stage": mv.current_stage,
                "source_run_id": mv.run_id,
                "tags": dict(mv.tags or {}),
                "description": mv.description,
            }

        return cast(dict[str, object], await self._to_thread(_promote))

    async def list_model_versions(self, name: str | None = None) -> list[dict[str, object]]:
        model_name = name or self._registered_model_name

        def _list() -> list[dict[str, object]]:
            versions = self._client.search_model_versions(f"name='{model_name}'")
            rows: list[dict[str, object]] = []
            for mv in versions:
                rows.append(
                    {
                        "name": model_name,
                        "version": str(mv.version),
                        "version_label": (mv.tags or {}).get("version_label") or str(mv.version),
                        "current_stage": mv.current_stage,
                        "source_run_id": mv.run_id,
                        "tags": dict(mv.tags or {}),
                        "description": mv.description,
                    }
                )
            return rows

        return cast(list[dict[str, object]], await self._to_thread(_list))
