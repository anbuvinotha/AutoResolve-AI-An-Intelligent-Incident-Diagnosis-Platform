"""Tests for Bronze contracts, plans, and quarantine helpers."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from autoresolve_dbx.bronze.contracts import BRONZE_COLUMNS, all_bronze_domains, get_bronze_source
from autoresolve_dbx.bronze.plan import (
    bronze_column_expressions,
    build_ingest_plan,
    cloud_files_options,
)
from autoresolve_dbx.bronze.quarantine import build_quarantine_event, quarantine_table_fqn


def test_all_domains_map_to_tables() -> None:
    domains = all_bronze_domains()
    assert domains == ("logs", "metrics", "alerts", "deployments")
    assert get_bronze_source("logs").table == "raw_logs"
    assert get_bronze_source("deployments").table == "raw_deployment_events"


def test_build_ingest_plan_paths() -> None:
    plan = build_ingest_plan("dev", "alerts", batch_id="batch1")
    assert plan.table_fqn == "autoresolve_dev.bronze.raw_alerts"
    assert plan.landing_path.endswith("/alerts")
    assert "/checkpoints/bronze/alerts" in plan.checkpoint_path
    assert "/schemas/bronze/alerts" in plan.schema_location
    assert plan.bad_records_path.endswith("/alerts/batch1")
    assert plan.batch_id == "batch1"
    assert plan.source_system == "alerts_export"


def test_cloud_files_options_text() -> None:
    plan = build_ingest_plan("dev", "logs", batch_id="b")
    opts = cloud_files_options(plan)
    assert opts["cloudFiles.format"] == "text"
    assert "badRecordsPath" in opts


def test_cloud_files_options_reject_bad_format() -> None:
    plan = build_ingest_plan("dev", "logs", batch_id="b", cloud_files_format="parquet")
    with pytest.raises(ValueError, match="unsupported cloudFiles.format"):
        cloud_files_options(plan)


def test_bronze_column_expressions_text() -> None:
    plan = build_ingest_plan("dev", "metrics", batch_id="b2")
    exprs = dict(bronze_column_expressions(plan))
    assert set(exprs) == set(BRONZE_COLUMNS)
    assert "value" in exprs["raw_payload"]
    assert exprs["_batch_id"] == "'b2'"


def test_bronze_column_expressions_json() -> None:
    plan = build_ingest_plan("dev", "metrics", batch_id="b3", cloud_files_format="json")
    exprs = dict(bronze_column_expressions(plan))
    assert "to_json" in exprs["raw_payload"]


def test_quarantine_event() -> None:
    event = build_quarantine_event(
        "logs",
        reason_code="unreadable_file",
        source_file="/Volumes/autoresolve_dev/bronze/landing/logs/bad.bin",
        batch_id="b",
    )
    row = event.as_row()
    assert row["source_domain"] == "logs"
    assert row["reason_code"] == "unreadable_file"
    assert quarantine_table_fqn("dev") == "autoresolve_dev.ops.bronze_quarantine_files"


def test_unknown_domain() -> None:
    with pytest.raises(ValueError):
        get_bronze_source("traces")
