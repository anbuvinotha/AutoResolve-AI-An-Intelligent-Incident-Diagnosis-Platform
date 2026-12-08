"""Bronze pipeline entry wrappers used by notebooks/jobs."""

from __future__ import annotations

from typing import Any

from autoresolve_dbx.bronze.ingest import ingest_all_sources, ingest_source
from autoresolve_dbx.bronze.plan import BronzeIngestPlan


def run(
    spark: Any,
    env: str,
    domain: str = "all",
    **kwargs: Any,
) -> BronzeIngestPlan | list[BronzeIngestPlan]:
    """Notebook-friendly entrypoint.

    Args:
        spark: Active SparkSession.
        env: Target environment (dev|staging|prod|local).
        domain: One of logs|metrics|alerts|deployments or ``all``.
        **kwargs: Forwarded to ingest helpers (batch_id, cloud_files_format, ...).
    """

    if domain.strip().lower() == "all":
        return ingest_all_sources(spark, env, **kwargs)
    return ingest_source(spark, env, domain, **kwargs)
