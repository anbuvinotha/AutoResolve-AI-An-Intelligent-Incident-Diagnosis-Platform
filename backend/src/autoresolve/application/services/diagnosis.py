"""Application diagnosis service — RAG → LLM → structured result."""

from __future__ import annotations

import logging
from typing import Any
from uuid import uuid4

from autoresolve.application.services.rag import RagService
from autoresolve.core.errors import DependencyUnavailableError, ValidationError
from autoresolve.domain.entities import DiagnosisIncidentInput, RagIncidentInput
from autoresolve.domain.ports import LlmDiagnosisPort, MlflowPort

logger = logging.getLogger(__name__)


class DiagnosisService:
    """Run retrieval-augmented LLM diagnosis for an incident.

    Persistence / HTTP 202 workers arrive in later phases; this service produces the
    structured diagnosis contract (architecture §5.1) for a single execution.
    """

    def __init__(
        self,
        rag_service: RagService,
        llm: LlmDiagnosisPort,
        *,
        mlflow: MlflowPort | None = None,
        prompt_version: str = "diagnosis-prompt-v1",
    ) -> None:
        self._rag = rag_service
        self._llm = llm
        self._mlflow = mlflow
        self._prompt_version = prompt_version

    async def diagnose(
        self,
        incident: DiagnosisIncidentInput,
        *,
        rag_context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute RAG + LLM and return succeeded|failed diagnosis payload."""

        diagnosis_id = incident.diagnosis_id or str(uuid4())
        if not incident.incident_id.strip():
            raise ValidationError("incident_id is required")

        run_id: str | None = None
        if self._mlflow is not None:
            try:
                run_id = await self._mlflow.start_run(
                    {
                        "incident_id": incident.incident_id,
                        "diagnosis_id": diagnosis_id,
                        "prompt_version": self._prompt_version,
                        "service_id": incident.service_id,
                        "environment": incident.environment,
                    }
                )
            except Exception as exc:
                logger.warning("mlflow_start_failed error=%s", exc)
                run_id = None

        try:
            context = rag_context or await self._rag.build_context(
                RagIncidentInput(
                    incident_id=incident.incident_id,
                    service_id=incident.service_id,
                    environment=incident.environment,
                    title=incident.title,
                    summary=incident.summary,
                    severity=incident.severity,
                    signal_summaries=incident.signal_summaries,
                )
            )
        except DependencyUnavailableError as exc:
            result = self._failed(
                incident_id=incident.incident_id,
                diagnosis_id=diagnosis_id,
                error_code=exc.code or "retriever_unavailable",
                error_message=exc.message,
                mlflow_run_id=run_id,
            )
            await self._end_mlflow(run_id, status="FAILED")
            return result
        except Exception as exc:
            result = self._failed(
                incident_id=incident.incident_id,
                diagnosis_id=diagnosis_id,
                error_code="retriever_unavailable",
                error_message=str(exc),
                mlflow_run_id=run_id,
            )
            await self._end_mlflow(run_id, status="FAILED")
            return result

        prompt_payload = context.get("prompt_payload")
        if not isinstance(prompt_payload, dict):
            result = self._failed(
                incident_id=incident.incident_id,
                diagnosis_id=diagnosis_id,
                error_code="rag_invalid_context",
                error_message="RAG context missing prompt_payload",
                rag_context=context,
                mlflow_run_id=run_id,
            )
            await self._end_mlflow(run_id, status="FAILED")
            return result

        try:
            llm_out = await self._llm.generate(prompt_payload)
        except DependencyUnavailableError as exc:
            result = self._failed(
                incident_id=incident.incident_id,
                diagnosis_id=diagnosis_id,
                error_code=exc.code or "llm_unavailable",
                error_message=exc.message,
                rag_context=context,
                mlflow_run_id=run_id,
            )
            await self._end_mlflow(run_id, status="FAILED")
            return result
        except Exception as exc:
            result = self._failed(
                incident_id=incident.incident_id,
                diagnosis_id=diagnosis_id,
                error_code="llm_unavailable",
                error_message=str(exc),
                rag_context=context,
                mlflow_run_id=run_id,
            )
            await self._end_mlflow(run_id, status="FAILED")
            return result

        return await self._assemble(
            incident_id=incident.incident_id,
            diagnosis_id=diagnosis_id,
            llm_out=dict(llm_out),
            rag_context=context,
            mlflow_run_id=run_id,
        )

    async def _assemble(
        self,
        *,
        incident_id: str,
        diagnosis_id: str,
        llm_out: dict[str, Any],
        rag_context: dict[str, Any],
        mlflow_run_id: str | None,
    ) -> dict[str, Any]:
        try:
            from autoresolve_dbx.llm.assemble import (  # type: ignore[import-not-found]
                build_succeeded_diagnosis,
            )
            from autoresolve_dbx.llm.parse import (  # type: ignore[import-not-found]
                LlmParseError,
                normalize_llm_draft,
                parse_llm_output,
            )
        except ImportError:
            return await self._assemble_fallback(
                incident_id=incident_id,
                diagnosis_id=diagnosis_id,
                llm_out=llm_out,
                rag_context=rag_context,
                mlflow_run_id=mlflow_run_id,
            )

        model_version = str(llm_out.get("model_version") or "unknown")
        try:
            if llm_out.get("root_cause_hypothesis"):
                draft = normalize_llm_draft(llm_out)
            elif llm_out.get("raw_text"):
                draft = parse_llm_output(str(llm_out["raw_text"]))
            else:
                raise LlmParseError("LLM output missing raw_text and structured fields")
            result = build_succeeded_diagnosis(
                incident_id=incident_id,
                diagnosis_id=diagnosis_id,
                draft=draft,
                rag_context=rag_context,
                model_version=model_version,
                prompt_version=self._prompt_version,
                mlflow_run_id=mlflow_run_id,
            )
            await self._finalize_mlflow(mlflow_run_id, status="FINISHED", result=dict(result))
            logger.info(
                "diagnosis_succeeded incident_id=%s diagnosis_id=%s confidence=%s",
                incident_id,
                diagnosis_id,
                result.get("confidence"),
            )
            return dict(result)
        except LlmParseError as exc:
            result = self._failed(
                incident_id=incident_id,
                diagnosis_id=diagnosis_id,
                error_code="llm_invalid_output",
                error_message=str(exc),
                rag_context=rag_context,
                model_version=model_version,
                mlflow_run_id=mlflow_run_id,
            )
            await self._finalize_mlflow(mlflow_run_id, status="FAILED", result=result)
            return result

    async def _assemble_fallback(
        self,
        *,
        incident_id: str,
        diagnosis_id: str,
        llm_out: dict[str, Any],
        rag_context: dict[str, Any],
        mlflow_run_id: str | None,
    ) -> dict[str, Any]:
        hypothesis = str(llm_out.get("root_cause_hypothesis") or "").strip()
        actions = llm_out.get("recommended_actions")
        if not hypothesis or not isinstance(actions, list) or not actions:
            result = self._failed(
                incident_id=incident_id,
                diagnosis_id=diagnosis_id,
                error_code="llm_invalid_output",
                error_message="structured LLM fields incomplete (dbx assemble unavailable)",
                rag_context=rag_context,
                mlflow_run_id=mlflow_run_id,
            )
            await self._end_mlflow(mlflow_run_id, status="FAILED")
            return result
        from datetime import UTC, datetime

        now = datetime.now(tz=UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        raw_citations = rag_context.get("citations")
        citations = raw_citations if isinstance(raw_citations, list) else []
        result = {
            "incident_id": incident_id,
            "diagnosis_id": diagnosis_id,
            "status": "succeeded",
            "root_cause_hypothesis": hypothesis,
            "confidence": float(llm_out.get("confidence") or 0.0),
            "evidence": citations,
            "similar_incidents": llm_out.get("similar_incidents") or [],
            "recommended_actions": [str(a) for a in actions],
            "model_version": llm_out.get("model_version"),
            "prompt_version": self._prompt_version,
            "retriever_version": rag_context.get("retriever_version"),
            "mlflow_run_id": mlflow_run_id,
            "error_code": None,
            "error_message": None,
            "generated_at": now,
            "completed_at": now,
        }
        await self._finalize_mlflow(mlflow_run_id, status="FINISHED", result=result)
        return result

    def _failed(
        self,
        *,
        incident_id: str,
        diagnosis_id: str,
        error_code: str,
        error_message: str,
        rag_context: dict[str, Any] | None = None,
        model_version: str | None = None,
        mlflow_run_id: str | None = None,
    ) -> dict[str, Any]:
        try:
            from autoresolve_dbx.llm.assemble import build_failed_diagnosis

            return dict(
                build_failed_diagnosis(
                    incident_id=incident_id,
                    diagnosis_id=diagnosis_id,
                    error_code=error_code,
                    error_message=error_message,
                    rag_context=rag_context,
                    model_version=model_version,
                    prompt_version=self._prompt_version,
                    mlflow_run_id=mlflow_run_id,
                )
            )
        except ImportError:
            from datetime import UTC, datetime

            now = datetime.now(tz=UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
            return {
                "incident_id": incident_id,
                "diagnosis_id": diagnosis_id,
                "status": "failed",
                "root_cause_hypothesis": None,
                "confidence": None,
                "evidence": [],
                "similar_incidents": [],
                "recommended_actions": [],
                "model_version": model_version,
                "prompt_version": self._prompt_version,
                "retriever_version": (rag_context or {}).get("retriever_version"),
                "mlflow_run_id": mlflow_run_id,
                "error_code": error_code,
                "error_message": error_message,
                "generated_at": now,
                "completed_at": now,
            }

    async def _finalize_mlflow(
        self,
        run_id: str | None,
        *,
        status: str,
        result: dict[str, Any] | None = None,
    ) -> None:
        if result is not None:
            evidence = result.get("evidence") or []
            params = {
                "status": str(result.get("status") or status),
                "model_version": str(result.get("model_version") or ""),
                "prompt_version": str(result.get("prompt_version") or self._prompt_version),
                "retriever_version": str(result.get("retriever_version") or ""),
            }
            if result.get("error_code"):
                params["error_code"] = str(result["error_code"])
            metrics: dict[str, float] = {
                "evidence_count": float(len(evidence) if isinstance(evidence, list) else 0),
            }
            if result.get("confidence") is not None:
                try:
                    metrics["confidence"] = float(result["confidence"])
                except (TypeError, ValueError):
                    pass
            await self._log_mlflow(run_id, params=params, metrics=metrics)
        await self._end_mlflow(run_id, status=status)

    async def _log_mlflow(
        self,
        run_id: str | None,
        *,
        params: dict[str, str] | None = None,
        metrics: dict[str, float] | None = None,
    ) -> None:
        if self._mlflow is None or not run_id:
            return
        try:
            if params:
                await self._mlflow.log_params(run_id, params)
            if metrics and hasattr(self._mlflow, "log_metrics"):
                await self._mlflow.log_metrics(run_id, metrics)
        except Exception as exc:
            logger.warning("mlflow_log_failed error=%s", exc)

    async def _end_mlflow(self, run_id: str | None, *, status: str) -> None:
        if self._mlflow is None or not run_id:
            return
        try:
            await self._mlflow.end_run(run_id, status=status)
        except Exception as exc:
            logger.warning("mlflow_end_failed error=%s", exc)
