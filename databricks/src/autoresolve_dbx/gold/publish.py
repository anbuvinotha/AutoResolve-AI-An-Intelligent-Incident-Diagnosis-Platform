"""Gold publish orchestration from Silver tables."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from autoresolve_dbx.bronze.plan import new_batch_id
from autoresolve_dbx.gold.contracts import GoldPublishConfig
from autoresolve_dbx.gold.incidents import IncidentDraft, build_incidents_from_correlation
from autoresolve_dbx.gold.rca import build_system_draft_rcas
from autoresolve_dbx.naming import fq_table

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class GoldPublishResult:
    """Summary of a Gold publish run."""

    batch_id: str
    incidents: int
    rcas: int


def publish_from_silver_frames(
    correlated_rows: list[dict[str, Any]],
    alert_rows: list[dict[str, Any]],
    config: GoldPublishConfig,
    *,
    batch_id: str | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], GoldPublishResult]:
    """Pure publish path used by tests and Spark wrapper."""

    shared_batch = batch_id or new_batch_id()
    alerts_by_id = {str(row["signal_id"]): row for row in alert_rows}
    # Prefer anchors that are critical/high when filtering alert-only incidents.
    # Correlation rows already imply anchors; alert map supplies metadata.
    incidents = build_incidents_from_correlation(
        correlated_rows,
        alerts_by_id,
        batch_id=shared_batch,
    )
    # Keep only incidents whose severity is critical/high OR that have correlation edges.
    filtered: list[IncidentDraft] = []
    for inc in incidents:
        has_edges = (
            inc.related_log_count
            + inc.related_metric_count
            + inc.related_deployment_count
            + inc.related_alert_count
        ) > 0
        if inc.severity in {"critical", "high"} or has_edges:
            filtered.append(inc)

    incident_rows = [i.as_row() for i in filtered]
    rca_rows: list[dict[str, Any]] = []
    if config.draft_rca_enabled:
        rca_rows = [
            r.as_row()
            for r in build_system_draft_rcas(
                filtered,
                min_related_for_boost=config.min_related_for_draft_confidence_boost,
            )
        ]
    result = GoldPublishResult(
        batch_id=shared_batch,
        incidents=len(incident_rows),
        rcas=len(rca_rows),
    )
    return incident_rows, rca_rows, result


def _write_overwrite(spark: Any, table_fqn: str, rows: list[dict[str, Any]]) -> None:
    """Overwrite Gold serving snapshot for idempotent republish of current mart."""

    if not rows:
        # Write empty schema-compatible frame when possible by skipping.
        logger.info("gold_skip_empty_write table=%s", table_fqn)
        return
    df = spark.createDataFrame(rows)
    (
        df.write.format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "false")
        .saveAsTable(table_fqn)
    )


def run_gold_publish_spark(
    spark: Any,
    config: GoldPublishConfig,
    *,
    batch_id: str | None = None,
) -> GoldPublishResult:
    """Read Silver correlation + alerts and publish Gold marts."""

    if spark is None:
        raise ValueError("spark session is required")

    corr_fqn = fq_table(config.env, "silver", "correlated_signals")
    alerts_fqn = fq_table(config.env, "silver", "normalized_alerts")
    correlated_rows = [r.asDict(recursive=True) for r in spark.table(corr_fqn).collect()]
    alert_rows = [r.asDict(recursive=True) for r in spark.table(alerts_fqn).collect()]

    incident_rows, rca_rows, result = publish_from_silver_frames(
        correlated_rows, alert_rows, config, batch_id=batch_id
    )

    _write_overwrite(spark, fq_table(config.env, "gold", "incident_summary"), incident_rows)
    if config.draft_rca_enabled:
        _write_overwrite(spark, fq_table(config.env, "gold", "historical_rca"), rca_rows)

    logger.info(
        "gold_publish_complete batch_id=%s incidents=%s rcas=%s",
        result.batch_id,
        result.incidents,
        result.rcas,
    )
    return result
