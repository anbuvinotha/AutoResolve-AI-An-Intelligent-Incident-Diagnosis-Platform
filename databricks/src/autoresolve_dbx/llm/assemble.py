"""Assemble final diagnosis result envelopes (success / failure)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from autoresolve_dbx.llm.contracts import DEFAULT_MODEL_VERSION, PROMPT_VERSION
from autoresolve_dbx.llm.parse import LlmParseError, parse_llm_output


def _utc_now_iso() -> str:
    return datetime.now(tz=UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def merge_evidence(
    rag_citations: list[dict[str, Any]] | None,
    llm_evidence: list[dict[str, Any]] | None,
) -> list[dict[str, Any]]:
    """Prefer RAG citations as provenance; attach LLM notes when doc_id matches."""

    citations = [c for c in (rag_citations or []) if isinstance(c, dict)]
    notes_by_doc: dict[str, str] = {}
    for item in llm_evidence or []:
        if not isinstance(item, dict):
            continue
        doc_id = str(item.get("doc_id") or "").strip()
        note = str(item.get("note") or item.get("rationale") or "").strip()
        if doc_id and note:
            notes_by_doc[doc_id] = note

    merged: list[dict[str, Any]] = []
    seen: set[str] = set()
    for cite in citations:
        doc_id = str(cite.get("doc_id") or "")
        row = {
            "doc_id": doc_id or None,
            "source_type": cite.get("source_type"),
            "source_id": cite.get("source_id"),
            "snippet_hash": cite.get("snippet_hash"),
            "table": cite.get("table") or "ai.embedding_documents",
            "score": cite.get("score"),
            "rank": cite.get("rank"),
            "note": notes_by_doc.get(doc_id),
        }
        merged.append(row)
        if doc_id:
            seen.add(doc_id)

    for item in llm_evidence or []:
        if not isinstance(item, dict):
            continue
        doc_id = str(item.get("doc_id") or "").strip()
        if doc_id and doc_id in seen:
            continue
        merged.append(
            {
                "doc_id": doc_id or None,
                "note": item.get("note") or item.get("rationale"),
                "table": item.get("table"),
                "snippet_hash": item.get("snippet_hash"),
            }
        )
    return merged


def apply_evidence_confidence_floor(
    confidence: float,
    *,
    evidence_count: int,
) -> float:
    """Down-rank confidence when the model claims certainty without evidence."""

    if evidence_count <= 0:
        return min(confidence, 0.25)
    if evidence_count == 1:
        return min(confidence, 0.75)
    return confidence


def build_succeeded_diagnosis(
    *,
    incident_id: str,
    diagnosis_id: str | None,
    draft: dict[str, Any],
    rag_context: dict[str, Any],
    model_version: str,
    prompt_version: str = PROMPT_VERSION,
    mlflow_run_id: str | None = None,
    generated_at: str | None = None,
) -> dict[str, Any]:
    """Build a succeeded diagnosis payload matching architecture §5.1."""

    citations = rag_context.get("citations") if isinstance(rag_context.get("citations"), list) else []
    if not citations:
        payload = rag_context.get("prompt_payload")
        if isinstance(payload, dict) and isinstance(payload.get("citations"), list):
            citations = payload["citations"]

    evidence = merge_evidence(citations, draft.get("evidence") if isinstance(draft.get("evidence"), list) else [])
    confidence = apply_evidence_confidence_floor(
        float(draft["confidence"]),
        evidence_count=len(evidence),
    )
    now = generated_at or _utc_now_iso()
    payload = rag_context.get("prompt_payload")
    retriever_version = rag_context.get("retriever_version")
    if retriever_version is None and isinstance(payload, dict):
        retriever_version = payload.get("retriever_version")
    return {
        "incident_id": incident_id,
        "diagnosis_id": diagnosis_id or str(uuid4()),
        "status": "succeeded",
        "root_cause_hypothesis": draft["root_cause_hypothesis"],
        "confidence": confidence,
        "evidence": evidence,
        "similar_incidents": draft.get("similar_incidents") or [],
        "recommended_actions": draft["recommended_actions"],
        "model_version": model_version,
        "prompt_version": prompt_version,
        "retriever_version": retriever_version,
        "mlflow_run_id": mlflow_run_id,
        "error_code": None,
        "error_message": None,
        "notes": draft.get("notes"),
        "generated_at": now,
        "completed_at": now,
    }


def build_failed_diagnosis(
    *,
    incident_id: str,
    diagnosis_id: str | None,
    error_code: str,
    error_message: str,
    rag_context: dict[str, Any] | None = None,
    model_version: str | None = None,
    prompt_version: str = PROMPT_VERSION,
    mlflow_run_id: str | None = None,
    generated_at: str | None = None,
) -> dict[str, Any]:
    """Build a failed diagnosis payload."""

    now = generated_at or _utc_now_iso()
    rag = rag_context or {}
    return {
        "incident_id": incident_id,
        "diagnosis_id": diagnosis_id or str(uuid4()),
        "status": "failed",
        "root_cause_hypothesis": None,
        "confidence": None,
        "evidence": [],
        "similar_incidents": [],
        "recommended_actions": [],
        "model_version": model_version,
        "prompt_version": prompt_version,
        "retriever_version": rag.get("retriever_version"),
        "mlflow_run_id": mlflow_run_id,
        "error_code": error_code,
        "error_message": error_message,
        "notes": None,
        "generated_at": now,
        "completed_at": now,
    }


def assemble_from_model_text(
    *,
    incident_id: str,
    diagnosis_id: str | None,
    model_text: str,
    rag_context: dict[str, Any],
    model_version: str,
    prompt_version: str = PROMPT_VERSION,
    mlflow_run_id: str | None = None,
) -> dict[str, Any]:
    """Parse model text and assemble succeeded diagnosis, or raise LlmParseError."""

    draft = parse_llm_output(model_text)
    return build_succeeded_diagnosis(
        incident_id=incident_id,
        diagnosis_id=diagnosis_id,
        draft=draft,
        rag_context=rag_context,
        model_version=model_version or DEFAULT_MODEL_VERSION,
        prompt_version=prompt_version,
        mlflow_run_id=mlflow_run_id,
    )
