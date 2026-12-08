"""In-process async diagnosis worker (ADR-006 v1)."""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

from autoresolve.application.services.diagnosis import DiagnosisService
from autoresolve.application.services.incidents import IncidentService
from autoresolve.core.metrics import observe_diagnosis, set_queue_depth
from autoresolve.domain.entities import DiagnosisIncidentInput
from autoresolve.domain.ports import DiagnosisRepository

logger = logging.getLogger(__name__)


class DiagnosisWorker:
    """Background worker that drains a diagnosis queue."""

    def __init__(
        self,
        *,
        repository: DiagnosisRepository,
        diagnosis_service: DiagnosisService,
        incident_service: IncidentService,
        max_workers: int = 4,
    ) -> None:
        self._repo = repository
        self._diagnosis = diagnosis_service
        self._incidents = incident_service
        self._queue: asyncio.Queue[str] = asyncio.Queue()
        self._max_workers = max(1, max_workers)
        self._tasks: list[asyncio.Task[None]] = []
        self._stopped = asyncio.Event()

    def enqueue(self, diagnosis_id: str) -> None:
        self._queue.put_nowait(diagnosis_id)
        set_queue_depth(self._queue.qsize())

    async def start(self) -> None:
        self._stopped.clear()
        for idx in range(self._max_workers):
            self._tasks.append(asyncio.create_task(self._loop(idx), name=f"diagnosis-worker-{idx}"))
        logger.info("diagnosis_workers_started count=%s", self._max_workers)

    async def stop(self) -> None:
        self._stopped.set()
        for _ in self._tasks:
            self._queue.put_nowait("")  # wake
        await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks.clear()
        set_queue_depth(0)
        logger.info("diagnosis_workers_stopped")

    async def _loop(self, worker_id: int) -> None:
        while not self._stopped.is_set():
            diagnosis_id = await self._queue.get()
            set_queue_depth(self._queue.qsize())
            try:
                if not diagnosis_id or self._stopped.is_set():
                    continue
                await self._process(diagnosis_id)
            except Exception as exc:
                logger.exception(
                    "diagnosis_worker_error worker=%s diagnosis_id=%s error=%s",
                    worker_id,
                    diagnosis_id,
                    exc,
                )
                observe_diagnosis(status="failed", duration_seconds=0.0)
            finally:
                self._queue.task_done()
                set_queue_depth(self._queue.qsize())

    async def _process(self, diagnosis_id: str) -> None:
        row = await self._repo.get(diagnosis_id)
        if row is None:
            logger.warning("diagnosis_missing id=%s", diagnosis_id)
            return
        if str(row.get("status")) not in {"queued", "running"}:
            return
        await self._repo.update_result(diagnosis_id, {"status": "running"})
        started = time.perf_counter()

        incident_id = str(row["incident_id"])
        try:
            incident_row = await self._incidents.get_incident(incident_id)
        except Exception:
            incident_row = dict(row)

        signal_raw = incident_row.get("signal_summaries")
        signals: tuple[str, ...] = ()
        if isinstance(signal_raw, list):
            signals = tuple(str(s) for s in signal_raw)

        incident = DiagnosisIncidentInput(
            incident_id=incident_id,
            service_id=str(incident_row.get("service_id") or row.get("service_id") or "unknown"),
            environment=str(incident_row.get("environment") or row.get("environment") or "unknown"),
            title=str(incident_row.get("title") or row.get("title") or "") or None,
            summary=str(incident_row.get("summary") or row.get("summary") or "") or None,
            severity=str(incident_row.get("severity") or row.get("severity") or "") or None,
            signal_summaries=signals,
            diagnosis_id=diagnosis_id,
        )
        result = await self._diagnosis.diagnose(incident)
        status = str(result.get("status") or "failed")
        update: dict[str, Any] = {
            "status": status,
            "result_payload": result,
            "error_code": result.get("error_code"),
            "error_message": result.get("error_message"),
            "model_version": result.get("model_version"),
            "prompt_version": result.get("prompt_version"),
            "retriever_version": result.get("retriever_version"),
            "mlflow_run_id": result.get("mlflow_run_id"),
        }
        await self._repo.update_result(diagnosis_id, update)
        observe_diagnosis(status=status, duration_seconds=time.perf_counter() - started)
        logger.info(
            "diagnosis_finished diagnosis_id=%s status=%s",
            diagnosis_id,
            status,
        )
