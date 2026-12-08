"""Quarantine metadata helpers for Bronze ingest."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from autoresolve_dbx.bronze.contracts import QUARANTINE_SCHEMA, QUARANTINE_TABLE, get_bronze_source
from autoresolve_dbx.naming import fq_table


@dataclass(frozen=True, slots=True)
class QuarantineEvent:
    """One quarantine metadata row."""

    quarantine_id: str
    source_domain: str
    source_file: str | None
    quarantine_path: str | None
    reason_code: str
    reason_detail: str | None
    batch_id: str | None
    recorded_at: datetime

    def as_row(self) -> dict[str, Any]:
        return {
            "quarantine_id": self.quarantine_id,
            "source_domain": self.source_domain,
            "source_file": self.source_file,
            "quarantine_path": self.quarantine_path,
            "reason_code": self.reason_code,
            "reason_detail": self.reason_detail,
            "batch_id": self.batch_id,
            "recorded_at": self.recorded_at,
        }


def build_quarantine_event(
    domain: str,
    *,
    reason_code: str,
    reason_detail: str | None = None,
    source_file: str | None = None,
    quarantine_path: str | None = None,
    batch_id: str | None = None,
) -> QuarantineEvent:
    """Validate domain and create a quarantine event."""

    source = get_bronze_source(domain)
    if not reason_code.strip():
        raise ValueError("reason_code is required")
    return QuarantineEvent(
        quarantine_id=uuid.uuid4().hex,
        source_domain=source.domain,
        source_file=source_file,
        quarantine_path=quarantine_path,
        reason_code=reason_code.strip(),
        reason_detail=reason_detail,
        batch_id=batch_id,
        recorded_at=datetime.now(tz=UTC),
    )


def quarantine_table_fqn(env: str) -> str:
    """Fully qualified ops quarantine metadata table."""

    return fq_table(env, QUARANTINE_SCHEMA, QUARANTINE_TABLE)


def record_quarantine_events(spark: Any, env: str, events: list[QuarantineEvent]) -> None:
    """Append quarantine events to the ops Delta table."""

    if not events:
        return
    if spark is None:
        raise ValueError("spark session is required")
    rows = [event.as_row() for event in events]
    df = spark.createDataFrame(rows)
    (
        df.write.format("delta")
        .mode("append")
        .saveAsTable(quarantine_table_fqn(env))
    )
