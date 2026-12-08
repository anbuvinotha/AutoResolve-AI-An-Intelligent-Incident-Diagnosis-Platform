"""Build embeddable corpus records from Gold knowledge and RCA rows."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from autoresolve_dbx.embeddings.chunking import TextChunk, chunk_text, stable_doc_id
from autoresolve_dbx.embeddings.contracts import (
    SOURCE_KNOWLEDGE,
    SOURCE_RCA,
    EmbeddingJobConfig,
)
from autoresolve_dbx.knowledge.contracts import APPROVED_RCA_SOURCES


@dataclass(frozen=True, slots=True)
class CorpusDocument:
    """Pre-chunk corpus unit (article or RCA)."""

    source_type: str
    source_id: str
    text: str
    service_id: str | None
    environment: str | None
    severity: str | None
    approved: bool | None
    incident_id: str | None
    source_updated_at: datetime | None
    metadata: dict[str, Any]


@dataclass(frozen=True, slots=True)
class EmbeddingDocument:
    """Row for ai.embedding_documents prior to vector fill."""

    doc_id: str
    source_type: str
    source_id: str
    chunk_index: int
    text: str
    content_hash: str
    embedding: list[float] | None
    embedding_model: str
    embedding_version: str
    embedding_dim: int
    service_id: str | None
    environment: str | None
    severity: str | None
    approved: bool | None
    incident_id: str | None
    metadata: str
    source_updated_at: datetime | None
    embedded_at: datetime
    batch_id: str

    def as_row(self) -> dict[str, Any]:
        return {
            "doc_id": self.doc_id,
            "source_type": self.source_type,
            "source_id": self.source_id,
            "chunk_index": self.chunk_index,
            "text": self.text,
            "content_hash": self.content_hash,
            "embedding": self.embedding,
            "embedding_model": self.embedding_model,
            "embedding_version": self.embedding_version,
            "embedding_dim": self.embedding_dim,
            "service_id": self.service_id,
            "environment": self.environment,
            "severity": self.severity,
            "approved": self.approved,
            "incident_id": self.incident_id,
            "metadata": self.metadata,
            "source_updated_at": self.source_updated_at,
            "embedded_at": self.embedded_at,
            "_batch_id": self.batch_id,
        }


def _parse_dt(value: Any) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=UTC)
    if isinstance(value, str) and value.strip():
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    return None


def select_knowledge_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [r for r in rows if bool(r.get("approved")) is True]


def select_rca_rows(rows: list[dict[str, Any]], *, min_confidence: float) -> list[dict[str, Any]]:
    selected: list[dict[str, Any]] = []
    for row in rows:
        source = str(row.get("source") or "")
        if source in APPROVED_RCA_SOURCES:
            selected.append(row)
            continue
        if (
            source == "system_draft"
            and str(row.get("status") or "") == "resolved"
            and float(row.get("confidence") or 0.0) >= min_confidence
        ):
            selected.append(row)
    return selected


def knowledge_to_corpus(row: dict[str, Any]) -> CorpusDocument:
    title = str(row.get("title") or "").strip()
    body = str(row.get("body") or "").strip()
    text = f"{title}\n\n{body}".strip()
    return CorpusDocument(
        source_type=SOURCE_KNOWLEDGE,
        source_id=str(row["article_id"]),
        text=text,
        service_id=row.get("service_id"),
        environment=row.get("environment"),
        severity=None,
        approved=bool(row.get("approved")),
        incident_id=row.get("incident_id"),
        source_updated_at=_parse_dt(row.get("updated_at")),
        metadata={"source": row.get("source"), "source_type": row.get("source_type")},
    )


def rca_to_corpus(row: dict[str, Any]) -> CorpusDocument:
    root = str(row.get("root_cause_summary") or "").strip()
    resolution = str(row.get("resolution_summary") or "").strip()
    factors = row.get("contributing_factors")
    if isinstance(factors, str):
        factors_text = factors
    else:
        factors_text = json.dumps(factors or [])
    text = "\n\n".join(
        p for p in [root, f"Factors: {factors_text}" if factors_text else "", resolution]
        if p
    )
    return CorpusDocument(
        source_type=SOURCE_RCA,
        source_id=str(row["rca_id"]),
        text=text,
        service_id=row.get("service_id"),
        environment=row.get("environment"),
        severity=row.get("severity"),
        approved=str(row.get("source") or "") in APPROVED_RCA_SOURCES,
        incident_id=row.get("incident_id"),
        source_updated_at=_parse_dt(row.get("updated_at")),
        metadata={"source": row.get("source"), "confidence": row.get("confidence")},
    )


def filter_by_watermark(
    docs: list[CorpusDocument],
    *,
    last_source_updated_at: datetime | None,
    force_full: bool,
) -> list[CorpusDocument]:
    if force_full or last_source_updated_at is None:
        return docs

    def _aware(dt: datetime) -> datetime:
        return dt if dt.tzinfo else dt.replace(tzinfo=UTC)

    cutoff = _aware(last_source_updated_at)
    selected: list[CorpusDocument] = []
    for doc in docs:
        if doc.source_updated_at is None:
            selected.append(doc)
            continue
        if _aware(doc.source_updated_at) > cutoff:
            selected.append(doc)
    return selected


def corpus_to_embedding_docs(
    docs: list[CorpusDocument],
    config: EmbeddingJobConfig,
    *,
    batch_id: str,
    existing_hashes: dict[str, str] | None = None,
    embedded_at: datetime | None = None,
) -> list[EmbeddingDocument]:
    """Chunk corpus docs and skip unchanged hashes when provided."""

    now = embedded_at or datetime.now(tz=UTC)
    existing = existing_hashes or {}
    out: list[EmbeddingDocument] = []
    for doc in docs:
        chunks: list[TextChunk] = chunk_text(
            doc.text, chunk_size=config.chunk_size, chunk_overlap=config.chunk_overlap
        )
        for chunk in chunks:
            doc_id = stable_doc_id(
                doc.source_type, doc.source_id, chunk.chunk_index, config.embedding_version
            )
            if existing.get(doc_id) == chunk.content_hash:
                continue
            out.append(
                EmbeddingDocument(
                    doc_id=doc_id,
                    source_type=doc.source_type,
                    source_id=doc.source_id,
                    chunk_index=chunk.chunk_index,
                    text=chunk.text,
                    content_hash=chunk.content_hash,
                    embedding=None,
                    embedding_model=config.embedding_model,
                    embedding_version=config.embedding_version,
                    embedding_dim=config.embedding_dim,
                    service_id=doc.service_id,
                    environment=doc.environment,
                    severity=doc.severity,
                    approved=doc.approved,
                    incident_id=doc.incident_id,
                    metadata=json.dumps(doc.metadata),
                    source_updated_at=doc.source_updated_at,
                    embedded_at=now,
                    batch_id=batch_id,
                )
            )
    return out
