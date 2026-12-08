"""Tests for historical knowledge base curation."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
ROOT = Path(__file__).resolve().parents[1]
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from autoresolve_dbx.knowledge.articles import (
    article_from_feedback,
    article_from_rca,
    load_approved_docs_from_directory,
    stable_article_id,
)
from autoresolve_dbx.knowledge.contracts import KnowledgeIngestConfig
from autoresolve_dbx.knowledge.ingest import run_knowledge_ingest


def test_stable_article_id() -> None:
    assert stable_article_id("approved_doc", "a", "Title") == stable_article_id(
        "approved_doc", "a", "Title"
    )


def test_engineer_rca_auto_approved() -> None:
    config = KnowledgeIngestConfig(env="dev")
    article = article_from_rca(
        {
            "rca_id": "r1",
            "incident_id": "i1",
            "service_id": "checkout",
            "environment": "prod",
            "root_cause_summary": "Bad migration",
            "contributing_factors": json.dumps(["deploy"]),
            "resolution_summary": "Rollback",
            "confidence": 0.9,
            "source": "engineer",
            "status": "resolved",
            "severity": "high",
        },
        config,
        batch_id="b1",
    )
    assert article is not None
    assert article.approved is True
    assert article.source_type == "historical_rca"


def test_system_draft_requires_resolved_and_confidence() -> None:
    config = KnowledgeIngestConfig(env="dev", min_rca_confidence=0.55)
    low = article_from_rca(
        {
            "rca_id": "r2",
            "incident_id": "i2",
            "service_id": "checkout",
            "environment": "prod",
            "root_cause_summary": "Draft",
            "contributing_factors": "[]",
            "confidence": 0.4,
            "source": "system_draft",
            "status": "resolved",
            "severity": "high",
        },
        config,
        batch_id="b1",
    )
    assert low is None

    ok = article_from_rca(
        {
            "rca_id": "r3",
            "incident_id": "i3",
            "service_id": "checkout",
            "environment": "prod",
            "root_cause_summary": "Draft ok",
            "contributing_factors": ["error_logs_in_window"],
            "confidence": 0.7,
            "source": "system_draft",
            "status": "resolved",
            "severity": "critical",
        },
        config,
        batch_id="b1",
    )
    assert ok is not None
    assert ok.approved is False


def test_feedback_never_auto_approved() -> None:
    config = KnowledgeIngestConfig(env="dev")
    article = article_from_feedback(
        {
            "feedback_id": "f1",
            "incident_id": "i1",
            "rating": "agree",
            "corrected_root_cause": "Connection pool exhaustion",
            "notes": "Seen twice",
        },
        config,
        batch_id="b1",
    )
    assert article is not None
    assert article.approved is False


def test_feedback_ignored_without_correction() -> None:
    config = KnowledgeIngestConfig(env="dev")
    assert (
        article_from_feedback(
            {"feedback_id": "f2", "incident_id": "i1", "rating": "agree"},
            config,
            batch_id="b1",
        )
        is None
    )


def test_auto_approve_feedback_forbidden() -> None:
    with pytest.raises(ValueError, match="auto_approve_feedback"):
        KnowledgeIngestConfig(env="dev", auto_approve_feedback=True)


def test_load_sample_docs_and_ingest() -> None:
    docs_dir = ROOT / "sample_data" / "knowledge"
    docs = load_approved_docs_from_directory(docs_dir)
    assert len(docs) >= 2

    config = KnowledgeIngestConfig(env="dev")
    rows, result = run_knowledge_ingest(
        config,
        rca_rows=[
            {
                "rca_id": "r9",
                "incident_id": "i9",
                "service_id": "checkout",
                "environment": "prod",
                "root_cause_summary": "Engineer confirmed pool saturation",
                "contributing_factors": ["deploy"],
                "resolution_summary": "Increased pool",
                "confidence": 0.95,
                "source": "engineer",
                "status": "resolved",
                "severity": "high",
            }
        ],
        feedback_rows=[
            {
                "feedback_id": "f9",
                "incident_id": "i9",
                "rating": "partial",
                "corrected_root_cause": "Also DNS flake",
            }
        ],
        docs_dir=docs_dir,
        batch_id="kb1",
    )
    assert result.articles >= 3
    assert result.approved >= 2
    assert result.candidates >= 1
    assert any(r["source_type"] == "approved_doc" for r in rows)
    assert any(r["source_type"] == "feedback" and r["approved"] is False for r in rows)
