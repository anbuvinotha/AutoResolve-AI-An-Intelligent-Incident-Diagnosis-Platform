"""In-memory MLflow tracking + model registry (local/test)."""

from __future__ import annotations

import asyncio
from copy import deepcopy
from datetime import UTC, datetime
from typing import Any, cast
from uuid import uuid4

ALLOWED_STAGES = frozenset({"None", "Staging", "Production", "Archived"})


def _now() -> str:
    return datetime.now(tz=UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class InMemoryMlflowTracker:
    """Offline-complete MlflowPort + registry for tests and local Compose."""

    def __init__(self, *, experiment_name: str = "autoresolve-diagnosis") -> None:
        self.experiment_name = experiment_name
        self._runs: dict[str, dict[str, Any]] = {}
        self._models: dict[str, list[dict[str, Any]]] = {}
        self._lock = asyncio.Lock()

    async def start_run(self, tags: dict[str, str]) -> str | None:
        async with self._lock:
            run_id = str(uuid4())
            self._runs[run_id] = {
                "run_id": run_id,
                "experiment_name": self.experiment_name,
                "tags": dict(tags),
                "params": {},
                "metrics": {},
                "status": "RUNNING",
                "started_at": _now(),
                "ended_at": None,
            }
            return run_id

    async def log_params(self, run_id: str, params: dict[str, str]) -> None:
        async with self._lock:
            run = self._runs.get(run_id)
            if run is None:
                return
            run["params"].update({str(k): str(v) for k, v in params.items()})

    async def log_metrics(self, run_id: str, metrics: dict[str, float]) -> None:
        async with self._lock:
            run = self._runs.get(run_id)
            if run is None:
                return
            run["metrics"].update({str(k): float(v) for k, v in metrics.items()})

    async def end_run(self, run_id: str, *, status: str = "FINISHED") -> None:
        async with self._lock:
            run = self._runs.get(run_id)
            if run is None:
                return
            run["status"] = status
            run["ended_at"] = _now()

    async def register_model_version(
        self,
        *,
        name: str,
        version_label: str,
        source_run_id: str | None = None,
        tags: dict[str, str] | None = None,
        description: str | None = None,
    ) -> dict[str, object]:
        async with self._lock:
            versions = self._models.setdefault(name, [])
            version_num = str(len(versions) + 1)
            row = {
                "name": name,
                "version": version_num,
                "version_label": version_label,
                "current_stage": "None",
                "source_run_id": source_run_id,
                "tags": dict(tags or {}),
                "description": description,
                "created_at": _now(),
                "updated_at": _now(),
            }
            versions.append(row)
            return cast(dict[str, object], deepcopy(row))

    async def promote_model_version(
        self,
        *,
        name: str,
        version: str,
        stage: str,
        archive_existing: bool = True,
    ) -> dict[str, object]:
        if stage not in ALLOWED_STAGES:
            raise ValueError(f"stage must be one of {sorted(ALLOWED_STAGES)}")
        async with self._lock:
            versions = self._models.get(name) or []
            target = next((v for v in versions if str(v["version"]) == str(version)), None)
            if target is None:
                raise KeyError(f"model {name} version {version} not found")
            if archive_existing and stage in {"Staging", "Production"}:
                for other in versions:
                    if other is target:
                        continue
                    if other.get("current_stage") == stage:
                        other["current_stage"] = "Archived"
                        other["updated_at"] = _now()
            target["current_stage"] = stage
            target["updated_at"] = _now()
            return cast(dict[str, object], deepcopy(target))

    async def list_model_versions(self, name: str | None = None) -> list[dict[str, object]]:
        async with self._lock:
            if name:
                return [cast(dict[str, object], deepcopy(v)) for v in self._models.get(name, [])]
            rows: list[dict[str, object]] = []
            for versions in self._models.values():
                rows.extend(cast(dict[str, object], deepcopy(v)) for v in versions)
            rows.sort(key=lambda r: str(r.get("created_at") or ""), reverse=True)
            return rows

    async def get_run(self, run_id: str) -> dict[str, object] | None:
        async with self._lock:
            row = self._runs.get(run_id)
            return cast(dict[str, object], deepcopy(row)) if row else None
