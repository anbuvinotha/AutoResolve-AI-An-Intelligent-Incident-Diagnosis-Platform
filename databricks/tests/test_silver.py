"""Tests for Silver normalize / validate / correlate / batch processing."""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from autoresolve_dbx.silver.contracts import SilverTransformConfig, silver_tables
from autoresolve_dbx.silver.correlate import correlate_signals, in_window
from autoresolve_dbx.silver.normalize import BronzeRow, normalize_bronze_row
from autoresolve_dbx.silver.transform import process_all_domains
from autoresolve_dbx.silver.validate import expectation_catalog, validate_bronze_row


def _row(payload: dict, batch_id: str = "b1") -> BronzeRow:
    return BronzeRow(
        raw_payload=json.dumps(payload),
        ingested_at=datetime(2026, 8, 10, 12, 0, tzinfo=UTC),
        source_system="test",
        source_file="/tmp/a.json",
        batch_id=batch_id,
    )


def test_silver_tables() -> None:
    assert "correlated_signals" in silver_tables()
    assert "data_quality_quarantine" in silver_tables()


def test_normalize_alert_and_log() -> None:
    alert = normalize_bronze_row(
        "alerts",
        _row(
            {
                "alert_id": "a-1",
                "service": "Checkout",
                "env": "production",
                "severity": "critical",
                "title": "High errors",
                "timestamp": "2026-08-10T12:00:00Z",
            }
        ),
    )
    assert alert.service_id == "checkout"
    assert alert.environment == "prod"
    assert alert.severity == "critical"

    log = normalize_bronze_row(
        "logs",
        _row(
            {
                "service": "checkout",
                "env": "prod",
                "level": "ERROR",
                "message": "db timeout",
                "timestamp": "2026-08-10T12:05:00Z",
            }
        ),
    )
    assert log.severity == "high"


def test_normalize_missing_service_quarantine_reason() -> None:
    config = SilverTransformConfig(env="dev")
    result = validate_bronze_row("logs", _row({"message": "x", "env": "prod"}), config)
    assert result.ok is False
    assert result.reason_code == "missing_service_id"


def test_invalid_json() -> None:
    config = SilverTransformConfig(env="dev")
    row = BronzeRow(
        raw_payload="not-json",
        ingested_at=datetime.now(tz=UTC),
        source_system="t",
        source_file=None,
        batch_id="b",
    )
    result = validate_bronze_row("logs", row, config)
    assert result.reason_code == "invalid_json"


def test_correlation_window() -> None:
    center = datetime(2026, 8, 10, 12, 0, tzinfo=UTC)
    assert in_window(center + timedelta(minutes=10), center - timedelta(minutes=15), center + timedelta(minutes=15))
    assert not in_window(
        center + timedelta(minutes=20),
        center - timedelta(minutes=15),
        center + timedelta(minutes=15),
    )


def test_correlate_alert_to_log_and_deploy() -> None:
    alert = normalize_bronze_row(
        "alerts",
        _row(
            {
                "alert_id": "a-1",
                "service": "checkout",
                "env": "prod",
                "severity": "critical",
                "title": "errors",
                "timestamp": "2026-08-10T12:00:00Z",
            },
            batch_id="b",
        ),
    )
    log = normalize_bronze_row(
        "logs",
        _row(
            {
                "service": "checkout",
                "env": "prod",
                "level": "ERROR",
                "message": "timeout",
                "timestamp": "2026-08-10T12:03:00Z",
            },
            batch_id="b",
        ),
    )
    deploy = normalize_bronze_row(
        "deployments",
        _row(
            {
                "service": "checkout",
                "env": "prod",
                "deploy_id": "d-1",
                "version": "1.2.3",
                "status": "success",
                "timestamp": "2026-08-10T11:55:00Z",
            },
            batch_id="b",
        ),
    )
    other_service = normalize_bronze_row(
        "logs",
        _row(
            {
                "service": "billing",
                "env": "prod",
                "level": "ERROR",
                "message": "unrelated",
                "timestamp": "2026-08-10T12:01:00Z",
            },
            batch_id="b",
        ),
    )
    rows = correlate_signals(
        [alert, log, deploy, other_service],
        window_minutes=15,
        batch_id="b",
    )
    related_ids = {r.related_signal_id for r in rows}
    assert log.signal_id in related_ids
    assert deploy.signal_id in related_ids
    assert other_service.signal_id not in related_ids


def test_process_all_domains_batch() -> None:
    config = SilverTransformConfig(env="dev", correlation_window_minutes=15)
    domain_records = {
        "alerts": [
            {
                "raw_payload": json.dumps(
                    {
                        "alert_id": "a-9",
                        "service": "checkout",
                        "env": "prod",
                        "severity": "critical",
                        "title": "High error rate",
                        "timestamp": "2026-08-10T12:00:00Z",
                    }
                ),
                "_ingested_at": datetime(2026, 8, 10, 12, 0, tzinfo=UTC),
                "_source_system": "alerts_export",
                "_source_file": "a.json",
                "_batch_id": "bronze1",
            }
        ],
        "logs": [
            {
                "raw_payload": json.dumps(
                    {
                        "service": "checkout",
                        "env": "prod",
                        "level": "ERROR",
                        "message": "db timeout",
                        "timestamp": "2026-08-10T12:02:00Z",
                    }
                ),
                "_ingested_at": datetime(2026, 8, 10, 12, 1, tzinfo=UTC),
                "_source_system": "logs_export",
                "_source_file": "l.json",
                "_batch_id": "bronze1",
            }
        ],
        "metrics": [
            {
                "raw_payload": json.dumps({"name": "x"}),  # missing service -> quarantine
                "_ingested_at": datetime(2026, 8, 10, 12, 1, tzinfo=UTC),
                "_source_system": "metrics_export",
                "_source_file": "m.json",
                "_batch_id": "bronze1",
            }
        ],
        "deployments": [],
    }
    tables, quarantine, correlated, result = process_all_domains(domain_records, config, batch_id="silver1")
    assert result.accepted == 2
    assert result.quarantined == 1
    assert result.correlated_rows >= 1
    assert len(tables["normalized_alerts"]) == 1
    assert len(tables["normalized_logs"]) == 1
    assert quarantine[0]["reason_code"] == "missing_service_id"


def test_expectation_catalog_nonempty() -> None:
    assert len(expectation_catalog()) >= 3


def test_config_rejects_bad_window() -> None:
    with pytest.raises(ValueError):
        SilverTransformConfig(env="dev", correlation_window_minutes=0)
