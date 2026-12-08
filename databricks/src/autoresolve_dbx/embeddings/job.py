"""Embedding job orchestration with incremental watermarks."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from autoresolve_dbx.bronze.plan import new_batch_id
from autoresolve_dbx.embeddings.contracts import EmbeddingJobConfig
from autoresolve_dbx.embeddings.corpus import (
    corpus_to_embedding_docs,
    filter_by_watermark,
    knowledge_to_corpus,
    rca_to_corpus,
    select_knowledge_rows,
    select_rca_rows,
)
from autoresolve_dbx.embeddings.embedder import Embedder, HashEmbedder, resolve_embedder
from autoresolve_dbx.naming import fq_table

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class EmbeddingJobResult:
    """Summary of an embedding job run."""

    batch_id: str
    documents_written: int
    chunks_written: int
    embedding_model: str
    embedding_version: str
    watermark_source_updated_at: datetime | None


def build_corpus_documents(
    config: EmbeddingJobConfig,
    *,
    knowledge_rows: list[dict[str, Any]],
    rca_rows: list[dict[str, Any]],
) -> list[Any]:
    docs = []
    if config.include_knowledge:
        docs.extend(knowledge_to_corpus(r) for r in select_knowledge_rows(knowledge_rows))
    if config.include_rca:
        docs.extend(
            rca_to_corpus(r)
            for r in select_rca_rows(rca_rows, min_confidence=config.min_rca_confidence)
        )
    return docs


def run_embedding_job(
    config: EmbeddingJobConfig,
    *,
    knowledge_rows: list[dict[str, Any]],
    rca_rows: list[dict[str, Any]],
    existing_hashes: dict[str, str] | None = None,
    last_source_updated_at: datetime | None = None,
    embedder: Embedder | None = None,
    batch_id: str | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any], EmbeddingJobResult]:
    """Pure embedding job used by tests and Spark wrapper."""

    shared_batch = batch_id or new_batch_id()
    provider = embedder or HashEmbedder(config.embedding_dim)
    corpus = build_corpus_documents(config, knowledge_rows=knowledge_rows, rca_rows=rca_rows)
    corpus = filter_by_watermark(
        corpus,
        last_source_updated_at=last_source_updated_at,
        force_full=config.force_full_reembed,
    )
    pending = corpus_to_embedding_docs(
        corpus,
        config,
        batch_id=shared_batch,
        existing_hashes=existing_hashes,
    )

    rows: list[dict[str, Any]] = []
    if pending:
        vectors = provider.embed_texts([doc.text for doc in pending])
        if len(vectors) != len(pending):
            raise RuntimeError("embedder returned unexpected vector count")
        for doc, vector in zip(pending, vectors, strict=True):
            if len(vector) != config.embedding_dim:
                raise ValueError(
                    f"embedding dim mismatch: expected {config.embedding_dim}, got {len(vector)}"
                )
            row = doc.as_row()
            row["embedding"] = vector
            rows.append(row)

    max_source_updated = None
    for doc in corpus:
        if doc.source_updated_at is None:
            continue
        if max_source_updated is None or doc.source_updated_at > max_source_updated:
            max_source_updated = doc.source_updated_at

    watermark: dict[str, Any] = {
        "job_name": config.job_name,
        "embedding_model": config.embedding_model,
        "embedding_version": config.embedding_version,
        "last_success_at": datetime.now(tz=UTC),
        "last_source_updated_at": max_source_updated or last_source_updated_at,
        "documents_written": len({r["source_id"] for r in rows}) if rows else 0,
        "chunks_written": len(rows),
        "status": "succeeded",
        "detail": None,
        "_batch_id": shared_batch,
    }
    result = EmbeddingJobResult(
        batch_id=shared_batch,
        documents_written=int(watermark["documents_written"]),
        chunks_written=len(rows),
        embedding_model=config.embedding_model,
        embedding_version=config.embedding_version,
        watermark_source_updated_at=watermark["last_source_updated_at"],
    )
    return rows, watermark, result


def run_embedding_job_spark(
    spark: Any,
    config: EmbeddingJobConfig,
    *,
    prefer_http_embedder: bool = False,
    batch_id: str | None = None,
) -> EmbeddingJobResult:
    """Read Gold corpora, embed, merge into ai.embedding_documents, update watermark."""

    if spark is None:
        raise ValueError("spark session is required")

    knowledge_rows: list[dict[str, Any]] = []
    rca_rows: list[dict[str, Any]] = []
    if config.include_knowledge:
        kb = fq_table(config.env, "gold", "knowledge_base")
        knowledge_rows = [r.asDict(recursive=True) for r in spark.table(kb).collect()]
    if config.include_rca:
        rca = fq_table(config.env, "gold", "historical_rca")
        rca_rows = [r.asDict(recursive=True) for r in spark.table(rca).collect()]

    emb_fqn = fq_table(config.env, "ai", "embedding_documents")
    wm_fqn = fq_table(config.env, "ai", "embedding_job_watermark")

    existing_hashes: dict[str, str] = {}
    try:
        existing_df = spark.table(emb_fqn).where(
            f"embedding_version = '{config.embedding_version}'"
        )
        for row in existing_df.select("doc_id", "content_hash").collect():
            existing_hashes[str(row["doc_id"])] = str(row["content_hash"])
    except Exception:  # noqa: BLE001
        logger.info("embedding_documents_unavailable_or_empty table=%s", emb_fqn)

    last_source_updated_at = None
    try:
        wm_rows = (
            spark.table(wm_fqn)
            .where(
                f"job_name = '{config.job_name}' AND embedding_version = '{config.embedding_version}'"
            )
            .collect()
        )
        if wm_rows:
            last_source_updated_at = wm_rows[0]["last_source_updated_at"]
    except Exception:  # noqa: BLE001
        logger.info("embedding_watermark_unavailable table=%s", wm_fqn)

    embedder = resolve_embedder(config, prefer_http=prefer_http_embedder)
    rows, watermark, result = run_embedding_job(
        config,
        knowledge_rows=knowledge_rows,
        rca_rows=rca_rows,
        existing_hashes=existing_hashes,
        last_source_updated_at=last_source_updated_at,
        embedder=embedder,
        batch_id=batch_id,
    )

    if rows:
        df = spark.createDataFrame(rows)
        doc_ids = [r["doc_id"] for r in rows]
        try:
            spark.sql(
                f"DELETE FROM {emb_fqn} WHERE doc_id IN ({','.join(repr(i) for i in doc_ids)})"
            )
        except Exception:  # noqa: BLE001
            logger.info("embedding_delete_skipped table=%s", emb_fqn)
        df.write.format("delta").mode("append").saveAsTable(emb_fqn)

    wm_df = spark.createDataFrame([watermark])
    try:
        spark.sql(
            f"DELETE FROM {wm_fqn} WHERE job_name = '{config.job_name}' "
            f"AND embedding_version = '{config.embedding_version}'"
        )
    except Exception:  # noqa: BLE001
        logger.info("watermark_delete_skipped table=%s", wm_fqn)
    wm_df.write.format("delta").mode("append").saveAsTable(wm_fqn)

    logger.info(
        "embedding_job_complete batch_id=%s chunks=%s model=%s version=%s",
        result.batch_id,
        result.chunks_written,
        result.embedding_model,
        result.embedding_version,
    )
    return result
