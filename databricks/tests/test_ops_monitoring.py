"""Tests for pipeline monitoring SQL helpers."""

from __future__ import annotations

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from autoresolve_dbx.ops.monitoring import (
    bronze_quarantine_count_sql,
    gold_freshness_sql,
    recommended_job_notifications,
)


def test_gold_freshness_sql_contains_table() -> None:
    sql = gold_freshness_sql("dev", lag_minutes=15)
    assert "gold.incident_summary" in sql
    assert "15" in sql


def test_quarantine_sql() -> None:
    sql = bronze_quarantine_count_sql("dev")
    assert "ops.bronze_quarantine_files" in sql


def test_job_notification_template() -> None:
    notes = recommended_job_notifications()
    assert "{{PIPELINE_ONCALL_EMAIL}}" in notes["on_failure"]
