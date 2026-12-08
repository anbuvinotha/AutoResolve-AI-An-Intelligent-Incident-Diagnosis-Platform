"""Unit tests for VectorSearchRetriever adapter."""

from __future__ import annotations

import pytest

from autoresolve.core.config import Settings
from autoresolve.core.errors import DependencyUnavailableError
from autoresolve.infrastructure.vector import VectorSearchRetriever


class _FakeHit:
    def __init__(self, doc_id: str) -> None:
        self.doc_id = doc_id

    def as_dict(self) -> dict[str, object]:
        return {"doc_id": self.doc_id, "score": 0.9, "text": "t", "metadata": {}}


class _FakeClient:
    def similarity_search(self, query_text: str, *, top_k: int = 5, filters=None):
        assert query_text
        return [_FakeHit("d1")]


@pytest.mark.asyncio
async def test_retriever_search_with_injected_client() -> None:
    settings = Settings()
    retriever = VectorSearchRetriever.from_settings(settings, client=_FakeClient())
    hits = await retriever.search("timeout", top_k=3, filters={"service_id": "checkout"})
    assert hits[0]["doc_id"] == "d1"


@pytest.mark.asyncio
async def test_retriever_rejects_empty_query() -> None:
    retriever = VectorSearchRetriever.from_settings(Settings(), client=_FakeClient())
    with pytest.raises(ValueError):
        await retriever.search("  ")


@pytest.mark.asyncio
async def test_retriever_maps_client_errors() -> None:
    class Boom:
        def similarity_search(self, *args, **kwargs):
            raise RuntimeError("down")

    retriever = VectorSearchRetriever.from_settings(Settings(), client=Boom())
    with pytest.raises(DependencyUnavailableError) as exc:
        await retriever.search("x")
    assert exc.value.code == "retriever_unavailable"
