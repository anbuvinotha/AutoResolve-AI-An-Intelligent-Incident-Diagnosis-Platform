"""Vector Search pipeline entry wrappers."""

from __future__ import annotations

from typing import Any

from autoresolve_dbx.vector_search.contracts import VectorSearchSyncConfig
from autoresolve_dbx.vector_search.sync import VectorSearchSyncResult, run_vector_search_sync_spark


def run(
    spark: Any,
    env: str,
    *,
    embedding_version: str = "v1",
    dry_run: bool = True,
    trigger_sync: bool = False,
) -> VectorSearchSyncResult:
    config = VectorSearchSyncConfig(
        env=env,
        embedding_version=embedding_version,
        dry_run=dry_run,
        trigger_sync=trigger_sync and not dry_run,
    )
    return run_vector_search_sync_spark(spark, config)
