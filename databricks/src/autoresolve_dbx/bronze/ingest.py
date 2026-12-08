"""Spark Auto Loader execution for Bronze ingest.

Requires a Databricks Runtime / PySpark session at call time.
Plan assembly and options are unit-tested without Spark via ``plan.py``.
"""

from __future__ import annotations

import logging
from typing import Any

from autoresolve_dbx.bronze.contracts import all_bronze_domains
from autoresolve_dbx.bronze.plan import (
    BronzeIngestPlan,
    bronze_column_expressions,
    build_ingest_plan,
    cloud_files_options,
    new_batch_id,
)

logger = logging.getLogger(__name__)


def _require_spark(spark: Any) -> None:
    if spark is None:
        raise ValueError("spark session is required")


def read_cloud_files_stream(spark: Any, plan: BronzeIngestPlan) -> Any:
    """Create an Auto Loader readStream DataFrame for the plan."""

    _require_spark(spark)
    reader = spark.readStream.format("cloudFiles")
    for key, value in cloud_files_options(plan).items():
        reader = reader.option(key, value)
    return reader.load(plan.landing_path)


def decorate_bronze(df: Any, plan: BronzeIngestPlan) -> Any:
    """Project Auto Loader output into the Bronze contract columns."""

    exprs = bronze_column_expressions(plan)
    return df.selectExpr(*[f"{expr} AS {alias}" for alias, expr in exprs])


def write_bronze_available_now(df: Any, plan: BronzeIngestPlan) -> Any:
    """Write stream to Delta table with availableNow trigger (job-friendly)."""

    return (
        df.writeStream.format("delta")
        .option("checkpointLocation", plan.checkpoint_path)
        .outputMode("append")
        .trigger(availableNow=True)
        .toTable(plan.table_fqn)
    )


def ingest_source(
    spark: Any,
    env: str,
    domain: str,
    *,
    batch_id: str | None = None,
    source_system: str | None = None,
    cloud_files_format: str = "text",
    include_existing_files: bool = True,
    await_termination: bool = True,
) -> BronzeIngestPlan:
    """Run Bronze Auto Loader ingest for a single domain."""

    plan = build_ingest_plan(
        env,
        domain,
        batch_id=batch_id,
        source_system=source_system,
        cloud_files_format=cloud_files_format,
        include_existing_files=include_existing_files,
    )
    logger.info(
        "bronze_ingest_start domain=%s table=%s landing=%s batch_id=%s",
        plan.domain,
        plan.table_fqn,
        plan.landing_path,
        plan.batch_id,
    )
    raw = read_cloud_files_stream(spark, plan)
    decorated = decorate_bronze(raw, plan)
    query = write_bronze_available_now(decorated, plan)
    if await_termination:
        query.awaitTermination()
    logger.info("bronze_ingest_complete domain=%s batch_id=%s", plan.domain, plan.batch_id)
    return plan


def ingest_all_sources(
    spark: Any,
    env: str,
    *,
    batch_id: str | None = None,
    cloud_files_format: str = "text",
    domains: tuple[str, ...] | None = None,
) -> list[BronzeIngestPlan]:
    """Ingest all (or selected) Bronze domains sequentially."""

    selected = domains or all_bronze_domains()
    shared_batch = batch_id or new_batch_id()
    plans: list[BronzeIngestPlan] = []
    for domain in selected:
        plans.append(
            ingest_source(
                spark,
                env,
                domain,
                batch_id=shared_batch,
                cloud_files_format=cloud_files_format,
            )
        )
    return plans
