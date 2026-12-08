"""Tests for Gold incident and RCA publish logic."""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from autoresolve_dbx.gold.contracts import gold_tables
from autoresolve_dbx.gold.incidents import (
    map_alert_status_to_incident,
    stable_incident_id,
)
from autoresolve_dbx.gold.publish import publish_from_silver_frames
from autoresolve_dbx.gold.contracts import GoldPublishConfig
from autoresolve_dbx.gold.rca import draft_confidence, stable_rca_id
from autoresolve_dbx.gold.incidents import IncidentDraft


def test_gold_tables_include_serving_shells() -> None:
    tables = gold_tables()
    assert "incident_summary" in tables
    assert "historical_rca" in tables
    assert "knowledge_base" in tables
    assert "engineer_feedback" in tables


def test_status_mapping() -> None:
    assert map_alert_status_to_incident("resolved") == "resolved"
    assert map_alert_status_to_incident("acknowledged") == "mitigating"
    assert map_alert_status_to_incident(None) == "open"


def test_stable_ids_are_deterministic() -> None:
    a = stable_incident_id("checkout", "prod", "anchor1")
    b = stable_incident_id("checkout", "prod", "anchor1")
    assert a == b
    assert stable_rca_id(a) == stable_rca_id(a)


def test_publish_builds_incident_and_draft_rca() -> None:
    ts = datetime(2026, 8, 10, 12, 0, tzinfo=UTC)
    correlated = [
        {
            "correlation_key": "checkout|prod|anchor1",
            "anchor_signal_id": "anchor1",
            "anchor_alert_id": "a-1",
            "service_id": "checkout",
            "environment": "prod",
            "window_start": ts,
            "window_end": ts,
            "related_signal_id": "log1",
            "related_signal_type": "log",
            "related_event_time": ts,
            "severity": "high",
            "summary": "db timeout",
        },
        {
            "correlation_key": "checkout|prod|anchor1",
            "anchor_signal_id": "anchor1",
            "anchor_alert_id": "a-1",
            "service_id": "checkout",
            "environment": "prod",
            "window_start": ts,
            "window_end": ts,
            "related_signal_id": "dep1",
            "related_signal_type": "deployment",
            "related_event_time": ts,
            "severity": None,
            "summary": "d-1:1.2.3",
        },
    ]
    alerts = [
        {
            "signal_id": "anchor1",
            "alert_id": "a-1",
            "service_id": "checkout",
            "environment": "prod",
            "severity": "critical",
            "title": "High error rate",
            "status": "acknowledged",
            "event_time": ts,
        }
    ]
    config = GoldPublishConfig(env="dev")
    incidents, rcas, result = publish_from_silver_frames(
        correlated, alerts, config, batch_id="g1"
    )
    assert result.incidents == 1
    assert result.rcas == 1
    assert incidents[0]["status"] == "mitigating"
    assert incidents[0]["related_log_count"] == 1
    assert incidents[0]["related_deployment_count"] == 1
    assert incidents[0]["incident_id"] == stable_incident_id("checkout", "prod", "anchor1")
    assert rcas[0]["source"] == "system_draft"
    assert rcas[0]["confidence"] >= 0.35


def test_draft_confidence_boost_with_deploy() -> None:
    incident = IncidentDraft(
        incident_id="i1",
        service_id="checkout",
        environment="prod",
        severity="critical",
        status="open",
        title="t",
        summary="s",
        anchor_alert_id="a",
        anchor_signal_id="anch",
        correlation_key="k",
        window_start=datetime.now(tz=UTC),
        window_end=datetime.now(tz=UTC),
        opened_at=datetime.now(tz=UTC),
        updated_at=datetime.now(tz=UTC),
        resolved_at=None,
        related_log_count=1,
        related_metric_count=0,
        related_deployment_count=1,
        related_alert_count=0,
        related_signal_ids=["x"],
        signal_summaries=["db timeout"],
        batch_id="b",
        processed_at=datetime.now(tz=UTC),
    )
    assert draft_confidence(incident) >= 0.7
