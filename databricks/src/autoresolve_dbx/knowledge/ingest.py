"""Knowledge base ingest orchestration."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from autoresolve_dbx.bronze.plan import new_batch_id
from autoresolve_dbx.knowledge.articles import (
    KnowledgeArticle,
    article_from_approved_doc,
    article_from_feedback,
    article_from_rca,
    load_approved_docs_from_directory,
)
from autoresolve_dbx.knowledge.contracts import KnowledgeIngestConfig
from autoresolve_dbx.naming import fq_table

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class KnowledgeIngestResult:
    """Summary of a knowledge ingest run."""

    batch_id: str
    articles: int
    approved: int
    candidates: int
    by_source_type: dict[str, int]


def curate_articles(
    *,
    rca_rows: list[dict[str, Any]],
    feedback_rows: list[dict[str, Any]],
    approved_docs: list[dict[str, Any]],
    config: KnowledgeIngestConfig,
    batch_id: str | None = None,
) -> tuple[list[KnowledgeArticle], KnowledgeIngestResult]:
    """Apply curation rules across RCA, docs, and feedback inputs."""

    shared_batch = batch_id or new_batch_id()
    articles: list[KnowledgeArticle] = []

    for rca in rca_rows:
        article = article_from_rca(rca, config, batch_id=shared_batch)
        if article is not None:
            articles.append(article)

    for doc in approved_docs:
        articles.append(
            article_from_approved_doc(
                doc_id=str(doc.get("doc_id") or doc.get("id") or doc["title"]),
                title=str(doc["title"]),
                body=str(doc["body"]),
                service_id=doc.get("service_id"),
                environment=doc.get("environment"),
                tags=list(doc.get("tags") or []),
                config=config,
                batch_id=shared_batch,
            )
        )

    for feedback in feedback_rows:
        article = article_from_feedback(feedback, config, batch_id=shared_batch)
        if article is not None:
            articles.append(article)

    # De-dupe by article_id (last wins for stable republish within batch).
    deduped = {a.article_id: a for a in articles}
    final = list(deduped.values())
    by_type: dict[str, int] = {}
    for article in final:
        by_type[article.source_type] = by_type.get(article.source_type, 0) + 1

    result = KnowledgeIngestResult(
        batch_id=shared_batch,
        articles=len(final),
        approved=sum(1 for a in final if a.approved),
        candidates=sum(1 for a in final if not a.approved),
        by_source_type=by_type,
    )
    return final, result


def run_knowledge_ingest(
    config: KnowledgeIngestConfig,
    *,
    rca_rows: list[dict[str, Any]],
    feedback_rows: list[dict[str, Any]] | None = None,
    docs_dir: Path | None = None,
    approved_docs: list[dict[str, Any]] | None = None,
    batch_id: str | None = None,
) -> tuple[list[dict[str, Any]], KnowledgeIngestResult]:
    """Curate and return knowledge_base row dicts (Spark-free)."""

    docs = list(approved_docs or [])
    if docs_dir is not None:
        docs.extend(load_approved_docs_from_directory(docs_dir))

    articles, result = curate_articles(
        rca_rows=rca_rows,
        feedback_rows=feedback_rows or [],
        approved_docs=docs,
        config=config,
        batch_id=batch_id,
    )
    return [a.as_row() for a in articles], result


def run_knowledge_ingest_spark(
    spark: Any,
    config: KnowledgeIngestConfig,
    *,
    docs_dir: str | None = None,
    batch_id: str | None = None,
) -> KnowledgeIngestResult:
    """Read Gold RCA (+ optional feedback), curate, overwrite knowledge_base."""

    if spark is None:
        raise ValueError("spark session is required")

    rca_fqn = fq_table(config.env, "gold", "historical_rca")
    rca_rows = [r.asDict(recursive=True) for r in spark.table(rca_fqn).collect()]

    feedback_rows: list[dict[str, Any]] = []
    feedback_fqn = fq_table(config.env, "gold", "engineer_feedback")
    try:
        feedback_rows = [r.asDict(recursive=True) for r in spark.table(feedback_fqn).collect()]
    except Exception:  # noqa: BLE001 — table may be empty/unreadable early
        logger.info("knowledge_feedback_table_unavailable table=%s", feedback_fqn)

    docs_path = Path(docs_dir) if docs_dir else None
    rows, result = run_knowledge_ingest(
        config,
        rca_rows=rca_rows,
        feedback_rows=feedback_rows,
        docs_dir=docs_path,
        batch_id=batch_id,
    )

    table_fqn = fq_table(config.env, "gold", "knowledge_base")
    if rows:
        df = spark.createDataFrame(rows)
        (
            df.write.format("delta")
            .mode("overwrite")
            .option("overwriteSchema", "true")
            .saveAsTable(table_fqn)
        )
    logger.info(
        "knowledge_ingest_complete batch_id=%s articles=%s approved=%s candidates=%s",
        result.batch_id,
        result.articles,
        result.approved,
        result.candidates,
    )
    return result
