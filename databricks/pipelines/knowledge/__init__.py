"""Knowledge pipeline entry wrappers."""

from __future__ import annotations

from typing import Any

from autoresolve_dbx.knowledge.contracts import KnowledgeIngestConfig
from autoresolve_dbx.knowledge.ingest import KnowledgeIngestResult, run_knowledge_ingest_spark


def run(
    spark: Any,
    env: str,
    *,
    docs_dir: str | None = None,
    min_rca_confidence: float = 0.55,
) -> KnowledgeIngestResult:
    """Notebook-friendly knowledge ingest entrypoint."""

    config = KnowledgeIngestConfig(env=env, min_rca_confidence=min_rca_confidence)
    return run_knowledge_ingest_spark(spark, config, docs_dir=docs_dir)
