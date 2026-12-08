"""Tests for Vector Search filters, in-memory client, and sync planning."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from autoresolve_dbx.embeddings.embedder import HashEmbedder
from autoresolve_dbx.vector_search.client import InMemoryVectorSearchClient
from autoresolve_dbx.vector_search.contracts import (
    RetrievalFilters,
    VectorSearchIndexConfig,
    VectorSearchSyncConfig,
)
from autoresolve_dbx.vector_search.filters import (
    compile_filter_expression,
    compile_filters,
    filters_from_mapping,
)
from autoresolve_dbx.vector_search.sync import build_sync_plan, run_vector_search_sync


def test_index_naming() -> None:
    cfg = VectorSearchIndexConfig(env="dev", embedding_version="v1")
    assert cfg.name == "autoresolve_dev_incident_knowledge_v1"
    assert cfg.endpoint == "autoresolve_dev_vs_endpoint"
    assert cfg.source_table == "autoresolve_dev.ai.embedding_documents"


def test_compile_filters_defaults_approved_and_version() -> None:
    compiled = compile_filters(None)
    assert compiled["approved"] is True
    assert compiled["embedding_version"] == "v1"


def test_compile_filter_expression() -> None:
    expr = compile_filter_expression(
        RetrievalFilters(service_id="checkout", environment="prod", approved=True)
    )
    assert "service_id = 'checkout'" in expr
    assert "approved = true" in expr


def test_reject_unknown_filter() -> None:
    with pytest.raises(ValueError, match="unsupported filter"):
        filters_from_mapping({"not_a_filter": "x"})


def test_inmemory_search_respects_filters() -> None:
    emb = HashEmbedder(8)
    docs = [
        {
            "doc_id": "d1",
            "text": "checkout db timeout pool",
            "embedding": emb.embed_texts(["checkout db timeout pool"])[0],
            "service_id": "checkout",
            "environment": "prod",
            "approved": True,
            "embedding_version": "v1",
            "source_type": "knowledge_base",
            "source_id": "a1",
        },
        {
            "doc_id": "d2",
            "text": "billing invoice failure",
            "embedding": emb.embed_texts(["billing invoice failure"])[0],
            "service_id": "billing",
            "environment": "prod",
            "approved": True,
            "embedding_version": "v1",
            "source_type": "knowledge_base",
            "source_id": "a2",
        },
    ]
    client = InMemoryVectorSearchClient(docs, embedder=emb, embedding_dim=8)
    hits = client.similarity_search(
        "checkout timeout",
        top_k=5,
        filters={"service_id": "checkout", "environment": "prod", "approved": True},
    )
    assert hits
    assert all(h.metadata["service_id"] == "checkout" for h in hits)


def test_sync_dry_run_skips_trigger() -> None:
    config = VectorSearchSyncConfig(env="dev", dry_run=True, trigger_sync=True)
    plan = build_sync_plan(config, source_row_count=10)
    assert plan.dry_run is True
    called = {"n": 0}

    def trigger(_index: object) -> None:
        called["n"] += 1

    watermark, result = run_vector_search_sync(
        config, source_row_count=10, batch_id="vs1", trigger_fn=trigger
    )
    assert called["n"] == 0
    assert result.status == "skipped"
    assert watermark["documents_synced"] == 0


def test_sync_success_with_trigger() -> None:
    config = VectorSearchSyncConfig(env="dev", dry_run=False, trigger_sync=True)
    called = {"n": 0}

    def trigger(_index: object) -> None:
        called["n"] += 1

    watermark, result = run_vector_search_sync(
        config, source_row_count=3, batch_id="vs2", trigger_fn=trigger
    )
    assert called["n"] == 1
    assert result.status == "succeeded"
    assert watermark["documents_synced"] == 3
