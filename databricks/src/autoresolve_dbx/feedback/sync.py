"""Transform Postgres feedback rows into Gold engineer_feedback shape."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any


def to_gold_feedback_row(
    row: dict[str, Any],
    *,
    synced_at: datetime | None = None,
) -> dict[str, Any]:
    """Map API/Postgres feedback dict → gold.engineer_feedback columns."""

    stamp = synced_at or datetime.now(tz=UTC)
    created = row.get("created_at")
    return {
        "feedback_id": str(row["feedback_id"]),
        "diagnosis_id": str(row["diagnosis_id"]),
        "incident_id": str(row["incident_id"]),
        "user_id": row.get("user_id"),
        "rating": str(row["rating"]).strip().lower(),
        "corrected_root_cause": row.get("corrected_root_cause"),
        "notes": row.get("notes"),
        "service_id": row.get("service_id"),
        "environment": row.get("environment"),
        "created_at": created,
        "_synced_at": stamp.isoformat().replace("+00:00", "Z")
        if isinstance(stamp, datetime)
        else stamp,
    }


def to_gold_feedback_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    synced_at = datetime.now(tz=UTC)
    return [to_gold_feedback_row(r, synced_at=synced_at) for r in rows]
