"""Embeddings pipeline entry wrappers."""

from __future__ import annotations

from typing import Any

from autoresolve_dbx.embeddings.contracts import EmbeddingJobConfig
from autoresolve_dbx.embeddings.job import EmbeddingJobResult, run_embedding_job_spark


def run(
    spark: Any,
    env: str,
    *,
    embedding_model: str = "databricks-gte-large-en",
    embedding_version: str = "v1",
    embedding_dim: int = 1024,
    force_full_reembed: bool = False,
    prefer_http_embedder: bool = False,
) -> EmbeddingJobResult:
    """Notebook-friendly embedding job entrypoint."""

    config = EmbeddingJobConfig(
        env=env,
        embedding_model=embedding_model,
        embedding_version=embedding_version,
        embedding_dim=embedding_dim,
        force_full_reembed=force_full_reembed,
    )
    return run_embedding_job_spark(
        spark, config, prefer_http_embedder=prefer_http_embedder
    )
