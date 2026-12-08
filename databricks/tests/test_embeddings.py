"""Tests for embedding chunking, corpus selection, and incremental job."""

from __future__ import annotations

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from autoresolve_dbx.embeddings.chunking import chunk_text, content_hash, stable_doc_id
from autoresolve_dbx.embeddings.contracts import EmbeddingJobConfig
from autoresolve_dbx.embeddings.corpus import (
    filter_by_watermark,
    knowledge_to_corpus,
    select_knowledge_rows,
    select_rca_rows,
)
from autoresolve_dbx.embeddings.embedder import HashEmbedder
from autoresolve_dbx.embeddings.job import run_embedding_job


def test_chunk_text_overlap() -> None:
    text = "Sentence one. " * 80
    chunks = chunk_text(text, chunk_size=100, chunk_overlap=20)
    assert len(chunks) > 1
    assert chunks[0].chunk_index == 0
    assert content_hash(chunks[0].text) == chunks[0].content_hash


def test_stable_doc_id() -> None:
    assert stable_doc_id("knowledge_base", "a1", 0, "v1") == stable_doc_id(
        "knowledge_base", "a1", 0, "v1"
    )


def test_hash_embedder_dim_and_norm() -> None:
    emb = HashEmbedder(8)
    vectors = emb.embed_texts(["hello", "world"])
    assert len(vectors) == 2
    assert len(vectors[0]) == 8
    assert abs(sum(v * v for v in vectors[0]) - 1.0) < 1e-6


def test_select_knowledge_and_rca() -> None:
    kb = select_knowledge_rows(
        [{"article_id": "1", "approved": True}, {"article_id": "2", "approved": False}]
    )
    assert len(kb) == 1
    rca = select_rca_rows(
        [
            {"rca_id": "r1", "source": "engineer", "confidence": 0.9, "status": "resolved"},
            {
                "rca_id": "r2",
                "source": "system_draft",
                "confidence": 0.8,
                "status": "resolved",
            },
            {
                "rca_id": "r3",
                "source": "system_draft",
                "confidence": 0.2,
                "status": "resolved",
            },
        ],
        min_confidence=0.7,
    )
    assert {r["rca_id"] for r in rca} == {"r1", "r2"}


def test_watermark_filters_old_docs() -> None:
    now = datetime(2026, 8, 10, 12, 0, tzinfo=UTC)
    docs = [
        knowledge_to_corpus(
            {
                "article_id": "a1",
                "title": "New",
                "body": "body",
                "approved": True,
                "updated_at": now,
            }
        ),
        knowledge_to_corpus(
            {
                "article_id": "a2",
                "title": "Old",
                "body": "body",
                "approved": True,
                "updated_at": now - timedelta(days=2),
            }
        ),
    ]
    filtered = filter_by_watermark(
        docs, last_source_updated_at=now - timedelta(days=1), force_full=False
    )
    assert [d.source_id for d in filtered] == ["a1"]


def test_run_embedding_job_writes_vectors_and_skips_unchanged() -> None:
    config = EmbeddingJobConfig(env="dev", embedding_dim=16, chunk_size=200, chunk_overlap=20)
    knowledge_rows = [
        {
            "article_id": "a1",
            "title": "Checkout timeout",
            "body": "Increase DB pool size when errors spike.",
            "approved": True,
            "service_id": "checkout",
            "environment": "prod",
            "updated_at": datetime(2026, 8, 10, tzinfo=UTC),
            "source": "approved_doc",
            "source_type": "approved_doc",
        }
    ]
    rows, watermark, result = run_embedding_job(
        config,
        knowledge_rows=knowledge_rows,
        rca_rows=[],
        embedder=HashEmbedder(16),
        batch_id="e1",
    )
    assert result.chunks_written >= 1
    assert len(rows[0]["embedding"]) == 16
    assert watermark["status"] == "succeeded"

    # Second run with same hashes should write zero new chunks.
    existing = {r["doc_id"]: r["content_hash"] for r in rows}
    rows2, _, result2 = run_embedding_job(
        config,
        knowledge_rows=knowledge_rows,
        rca_rows=[],
        existing_hashes=existing,
        embedder=HashEmbedder(16),
        batch_id="e2",
    )
    assert result2.chunks_written == 0
    assert rows2 == []


def test_config_rejects_bad_overlap() -> None:
    with pytest.raises(ValueError):
        EmbeddingJobConfig(env="dev", chunk_size=100, chunk_overlap=100)
