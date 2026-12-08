"""Rank and diversify Vector Search hits for RAG packing."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from autoresolve_dbx.rag.contracts import SOURCE_TYPE_BOOST
from autoresolve_dbx.rag.safety import snippet_hash, truncate_snippet


@dataclass(frozen=True, slots=True)
class RankedEvidence:
    """A ranked evidence item with citation fields."""

    rank: int
    doc_id: str
    score: float
    adjusted_score: float
    text: str
    source_type: str | None
    source_id: str | None
    chunk_index: int | None
    service_id: str | None
    environment: str | None
    snippet_sha256_16: str

    def as_citation(self) -> dict[str, Any]:
        return {
            "rank": self.rank,
            "doc_id": self.doc_id,
            "source_type": self.source_type,
            "source_id": self.source_id,
            "chunk_index": self.chunk_index,
            "score": self.score,
            "adjusted_score": self.adjusted_score,
            "snippet_hash": self.snippet_sha256_16,
            "table": "ai.embedding_documents",
            "service_id": self.service_id,
            "environment": self.environment,
        }

    def as_evidence(self) -> dict[str, Any]:
        return {
            **self.as_citation(),
            "snippet": self.text,
        }


def _hit_metadata(hit: dict[str, Any]) -> dict[str, Any]:
    meta = hit.get("metadata")
    return meta if isinstance(meta, dict) else {}


def rank_hits(
    hits: list[dict[str, Any]],
    *,
    top_k: int,
    snippet_chars: int,
    diversify_by_source_id: bool = True,
) -> list[RankedEvidence]:
    """Re-rank hits with source-type boost and optional source_id diversification."""

    scored: list[tuple[float, float, dict[str, Any]]] = []
    for hit in hits:
        score = float(hit.get("score") or 0.0)
        meta = _hit_metadata(hit)
        source_type = str(meta.get("source_type") or "")
        boost = SOURCE_TYPE_BOOST.get(source_type, 1.0)
        adjusted = score * boost
        scored.append((adjusted, score, hit))
    scored.sort(key=lambda item: item[0], reverse=True)

    selected: list[RankedEvidence] = []
    seen_sources: set[str] = set()
    deferred: list[tuple[float, float, dict[str, Any]]] = []

    def _to_evidence(rank: int, adjusted: float, score: float, hit: dict[str, Any]) -> RankedEvidence:
        meta = _hit_metadata(hit)
        text = truncate_snippet(str(hit.get("text") or ""), max_chars=snippet_chars)
        return RankedEvidence(
            rank=rank,
            doc_id=str(hit.get("doc_id") or ""),
            score=score,
            adjusted_score=round(adjusted, 6),
            text=text,
            source_type=meta.get("source_type"),
            source_id=str(meta["source_id"]) if meta.get("source_id") is not None else None,
            chunk_index=int(meta["chunk_index"]) if meta.get("chunk_index") is not None else None,
            service_id=meta.get("service_id"),
            environment=meta.get("environment"),
            snippet_sha256_16=snippet_hash(text),
        )

    for adjusted, score, hit in scored:
        meta = _hit_metadata(hit)
        source_id = str(meta.get("source_id") or hit.get("doc_id") or "")
        if diversify_by_source_id and source_id in seen_sources:
            deferred.append((adjusted, score, hit))
            continue
        selected.append(_to_evidence(len(selected) + 1, adjusted, score, hit))
        seen_sources.add(source_id)
        if len(selected) >= top_k:
            break

    if len(selected) < top_k:
        for adjusted, score, hit in deferred:
            selected.append(_to_evidence(len(selected) + 1, adjusted, score, hit))
            if len(selected) >= top_k:
                break

    return selected
