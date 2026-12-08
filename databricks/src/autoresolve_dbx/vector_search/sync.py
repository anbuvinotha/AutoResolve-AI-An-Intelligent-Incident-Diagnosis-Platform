"""Vector Search index sync from ai.embedding_documents."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from autoresolve_dbx.bronze.plan import new_batch_id
from autoresolve_dbx.naming import fq_table
from autoresolve_dbx.vector_search.contracts import (
    VectorSearchIndexConfig,
    VectorSearchSyncConfig,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class VectorSearchSyncPlan:
    """Dry-run / execution plan for index sync."""

    index_name: str
    endpoint_name: str
    source_table: str
    embedding_version: str
    source_row_count: int
    sync_mode: str
    dry_run: bool

    def as_dict(self) -> dict[str, object]:
        return {
            "index_name": self.index_name,
            "endpoint_name": self.endpoint_name,
            "source_table": self.source_table,
            "embedding_version": self.embedding_version,
            "source_row_count": self.source_row_count,
            "sync_mode": self.sync_mode,
            "dry_run": self.dry_run,
        }


@dataclass(frozen=True, slots=True)
class VectorSearchSyncResult:
    """Outcome of a sync attempt."""

    batch_id: str
    index_name: str
    embedding_version: str
    documents_synced: int
    status: str
    detail: str | None
    plan: VectorSearchSyncPlan


def build_sync_plan(
    config: VectorSearchSyncConfig,
    *,
    source_row_count: int,
) -> VectorSearchSyncPlan:
    index = VectorSearchIndexConfig(
        env=config.env,
        embedding_version=config.embedding_version,
        embedding_dimension=config.embedding_dimension,
    )
    return VectorSearchSyncPlan(
        index_name=index.name,
        endpoint_name=index.endpoint,
        source_table=index.source_table,
        embedding_version=config.embedding_version,
        source_row_count=source_row_count,
        sync_mode=index.sync_mode,
        dry_run=config.dry_run,
    )


def run_vector_search_sync(
    config: VectorSearchSyncConfig,
    *,
    source_row_count: int,
    batch_id: str | None = None,
    trigger_fn: Any | None = None,
) -> tuple[dict[str, Any], VectorSearchSyncResult]:
    """Create sync watermark row and optionally trigger index sync via callback.

    ``trigger_fn`` receives ``VectorSearchIndexConfig`` and should perform SDK sync.
    When ``dry_run=True`` or ``trigger_sync=False``, status is ``skipped``.
    """

    shared_batch = batch_id or new_batch_id()
    index = VectorSearchIndexConfig(
        env=config.env,
        embedding_version=config.embedding_version,
        embedding_dimension=config.embedding_dimension,
    )
    plan = build_sync_plan(config, source_row_count=source_row_count)

    status = "succeeded"
    detail: str | None = None
    if config.dry_run or not config.trigger_sync:
        status = "skipped"
        detail = "dry_run" if config.dry_run else "trigger_sync_disabled"
    elif trigger_fn is not None:
        try:
            trigger_fn(index)
        except Exception as exc:  # noqa: BLE001
            status = "failed"
            detail = str(exc)
    else:
        status = "skipped"
        detail = "no_trigger_fn_provided"

    watermark = {
        "index_name": plan.index_name,
        "embedding_version": plan.embedding_version,
        "source_table": plan.source_table,
        "last_sync_at": datetime.now(tz=UTC),
        "documents_synced": source_row_count if status == "succeeded" else 0,
        "status": status,
        "detail": detail,
        "_batch_id": shared_batch,
    }
    result = VectorSearchSyncResult(
        batch_id=shared_batch,
        index_name=plan.index_name,
        embedding_version=plan.embedding_version,
        documents_synced=int(watermark["documents_synced"]),
        status=status,
        detail=detail,
        plan=plan,
    )
    return watermark, result


def default_databricks_trigger(index: VectorSearchIndexConfig) -> None:
    """Trigger a Delta-sync index update using Databricks Vector Search SDK."""

    import os

    try:
        from databricks.vector_search.client import VectorSearchClient
    except ImportError as exc:  # pragma: no cover
        raise ImportError("databricks-vectorsearch is required to trigger sync") from exc

    host = (os.getenv("DATABRICKS_HOST") or "").rstrip("/")
    token = os.getenv("DATABRICKS_TOKEN") or ""
    if not host or not token:
        raise ValueError("DATABRICKS_HOST and DATABRICKS_TOKEN are required to trigger sync")

    client = VectorSearchClient(workspace_url=host, personal_access_token=token)
    # Ensure endpoint/index exist is an operator bootstrap step; sync assumes created.
    vs_index = client.get_index(endpoint_name=index.endpoint, index_name=index.name)
    sync = getattr(vs_index, "sync", None) or getattr(vs_index, "wait_until_ready", None)
    if callable(sync):
        sync()
        return
    raise RuntimeError("Vector Search SDK index object does not expose sync()")


def run_vector_search_sync_spark(
    spark: Any,
    config: VectorSearchSyncConfig,
    *,
    batch_id: str | None = None,
) -> VectorSearchSyncResult:
    """Count embed docs for version, run sync plan, persist watermark."""

    if spark is None:
        raise ValueError("spark session is required")

    emb_fqn = fq_table(config.env, "ai", "embedding_documents")
    wm_fqn = fq_table(config.env, "ai", "vector_search_sync_watermark")
    count = (
        spark.table(emb_fqn)
        .where(f"embedding_version = '{config.embedding_version}'")
        .count()
    )

    trigger = None
    if config.trigger_sync and not config.dry_run:
        trigger = default_databricks_trigger

    watermark, result = run_vector_search_sync(
        config,
        source_row_count=int(count),
        batch_id=batch_id,
        trigger_fn=trigger,
    )

    wm_df = spark.createDataFrame([watermark])
    try:
        spark.sql(
            f"DELETE FROM {wm_fqn} WHERE index_name = '{result.index_name}' "
            f"AND embedding_version = '{result.embedding_version}'"
        )
    except Exception:  # noqa: BLE001
        logger.info("vector_search_watermark_delete_skipped table=%s", wm_fqn)
    wm_df.write.format("delta").mode("append").saveAsTable(wm_fqn)
    logger.info(
        "vector_search_sync_complete index=%s status=%s docs=%s",
        result.index_name,
        result.status,
        result.documents_synced,
    )
    return result
