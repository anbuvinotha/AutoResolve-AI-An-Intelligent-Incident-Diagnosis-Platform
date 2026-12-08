"""Batch Silver transform orchestration (uses Spark when provided)."""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from autoresolve_dbx.bronze.plan import new_batch_id
from autoresolve_dbx.naming import fq_table
from autoresolve_dbx.silver.contracts import (
    BRONZE_TO_SILVER,
    DOMAIN_TO_BRONZE_TABLE,
    SilverTransformConfig,
)
from autoresolve_dbx.silver.correlate import correlate_signals
from autoresolve_dbx.silver.normalize import BronzeRow, NormalizedSignal, normalized_to_table_row
from autoresolve_dbx.silver.validate import ExpectationResult, validate_bronze_row

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class SilverBatchResult:
    """Summary of a Silver processing batch."""

    batch_id: str
    accepted: int
    quarantined: int
    correlated_rows: int
    domains: tuple[str, ...]


def _row_from_bronze_dict(data: dict[str, Any]) -> BronzeRow:
    ingested = data.get("_ingested_at")
    if isinstance(ingested, str):
        ingested_at = datetime.fromisoformat(ingested.replace("Z", "+00:00"))
    elif isinstance(ingested, datetime):
        ingested_at = ingested
    else:
        ingested_at = datetime.now(tz=UTC)
    return BronzeRow(
        raw_payload=str(data["raw_payload"]),
        ingested_at=ingested_at if ingested_at.tzinfo else ingested_at.replace(tzinfo=UTC),
        source_system=str(data.get("_source_system") or "unknown"),
        source_file=data.get("_source_file"),
        batch_id=str(data.get("_batch_id") or "unknown"),
    )


def process_bronze_records(
    domain: str,
    records: list[dict[str, Any]],
    config: SilverTransformConfig,
) -> tuple[list[NormalizedSignal], list[dict[str, Any]]]:
    """Process in-memory bronze dict rows into accepted signals + quarantine rows."""

    accepted: list[NormalizedSignal] = []
    quarantined: list[dict[str, Any]] = []
    for record in records:
        row = _row_from_bronze_dict(record)
        result: ExpectationResult = validate_bronze_row(domain, row, config)
        if result.ok and result.signal is not None:
            accepted.append(result.signal)
            continue
        quarantined.append(
            {
                "quarantine_id": uuid.uuid4().hex,
                "source_table": DOMAIN_TO_BRONZE_TABLE[domain],
                "signal_id": result.signal.signal_id if result.signal else None,
                "reason_code": result.reason_code or "validation_failed",
                "reason_detail": result.reason_detail,
                "raw_payload": row.raw_payload,
                "bronze_batch_id": row.batch_id,
                "recorded_at": datetime.now(tz=UTC),
            }
        )
    return accepted, quarantined


def process_all_domains(
    domain_records: dict[str, list[dict[str, Any]]],
    config: SilverTransformConfig,
    *,
    batch_id: str | None = None,
) -> tuple[dict[str, list[dict[str, Any]]], list[dict[str, Any]], list[dict[str, Any]], SilverBatchResult]:
    """Normalize all domains, correlate, and return table-oriented row dicts."""

    shared_batch = batch_id or new_batch_id()
    accepted_all: list[NormalizedSignal] = []
    table_rows: dict[str, list[dict[str, Any]]] = {name: [] for name in BRONZE_TO_SILVER.values()}
    quarantine_rows: list[dict[str, Any]] = []

    for domain, records in domain_records.items():
        accepted, quarantined = process_bronze_records(domain, records, config)
        quarantine_rows.extend(quarantined)
        for signal in accepted:
            silver_table = BRONZE_TO_SILVER[DOMAIN_TO_BRONZE_TABLE[domain]]
            table_rows[silver_table].append(normalized_to_table_row(signal))
            accepted_all.append(signal)

    correlated = [
        row.as_row()
        for row in correlate_signals(
            accepted_all,
            window_minutes=config.correlation_window_minutes,
            anchor_severities=config.anchor_severities,
            batch_id=shared_batch,
        )
    ]
    result = SilverBatchResult(
        batch_id=shared_batch,
        accepted=len(accepted_all),
        quarantined=len(quarantine_rows),
        correlated_rows=len(correlated),
        domains=tuple(domain_records.keys()),
    )
    return table_rows, quarantine_rows, correlated, result


def _write_rows(spark: Any, table_fqn: str, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    df = spark.createDataFrame(rows)
    df.write.format("delta").mode("append").saveAsTable(table_fqn)


def run_silver_transform_spark(
    spark: Any,
    config: SilverTransformConfig,
    *,
    batch_id: str | None = None,
    domains: tuple[str, ...] = ("logs", "metrics", "alerts", "deployments"),
) -> SilverBatchResult:
    """Read Bronze tables via Spark, transform, append to Silver tables.

    Requires an active SparkSession and existing Bronze tables.
    """

    if spark is None:
        raise ValueError("spark session is required")

    domain_records: dict[str, list[dict[str, Any]]] = {}
    for domain in domains:
        bronze_table = fq_table(config.env, "bronze", DOMAIN_TO_BRONZE_TABLE[domain])
        logger.info("silver_read_bronze table=%s", bronze_table)
        df = spark.table(bronze_table)
        domain_records[domain] = [row.asDict(recursive=True) for row in df.collect()]

    table_rows, quarantine_rows, correlated, result = process_all_domains(
        domain_records, config, batch_id=batch_id
    )

    for bronze_table, silver_table in BRONZE_TO_SILVER.items():
        _write_rows(
            spark,
            fq_table(config.env, "silver", silver_table),
            table_rows.get(silver_table, []),
        )
    _write_rows(
        spark,
        fq_table(config.env, "silver", "data_quality_quarantine"),
        quarantine_rows,
    )
    _write_rows(
        spark,
        fq_table(config.env, "silver", "correlated_signals"),
        correlated,
    )
    logger.info(
        "silver_transform_complete batch_id=%s accepted=%s quarantined=%s correlated=%s",
        result.batch_id,
        result.accepted,
        result.quarantined,
        result.correlated_rows,
    )
    return result
