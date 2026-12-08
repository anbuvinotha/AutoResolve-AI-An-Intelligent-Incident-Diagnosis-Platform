"""Tests for feedback → Gold row mapping."""

from __future__ import annotations

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from autoresolve_dbx.feedback.sync import to_gold_feedback_row, to_gold_feedback_rows


def test_to_gold_feedback_row() -> None:
    row = to_gold_feedback_row(
        {
            "feedback_id": "f1",
            "diagnosis_id": "d1",
            "incident_id": "i1",
            "user_id": "u1",
            "rating": "Agree",
            "corrected_root_cause": "pool",
            "notes": "n",
            "service_id": "checkout",
            "environment": "prod",
            "created_at": "2026-08-10T00:00:00Z",
        }
    )
    assert row["feedback_id"] == "f1"
    assert row["rating"] == "agree"
    assert row["service_id"] == "checkout"
    assert "_synced_at" in row


def test_batch_mapping() -> None:
    rows = to_gold_feedback_rows(
        [
            {
                "feedback_id": "f1",
                "diagnosis_id": "d1",
                "incident_id": "i1",
                "rating": "disagree",
            }
        ]
    )
    assert len(rows) == 1
    assert rows[0]["rating"] == "disagree"
