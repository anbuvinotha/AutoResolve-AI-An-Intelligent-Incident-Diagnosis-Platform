"""RAG orchestration helpers."""

from __future__ import annotations

from typing import Any, Protocol

from autoresolve_dbx.rag.contracts import RagConfig
from autoresolve_dbx.rag.pack import PackedRagContext, assemble_rag_context_from_hits
from autoresolve_dbx.rag.query import IncidentContext, build_retrieval_filters, build_retrieval_query


class SupportsSimilaritySearch(Protocol):
    def similarity_search(
        self,
        query_text: str,
        *,
        top_k: int = 5,
        filters: dict[str, Any] | None = None,
    ) -> list[Any]:
        ...


def retrieve_and_pack(
    client: SupportsSimilaritySearch,
    incident: IncidentContext,
    *,
    config: RagConfig | None = None,
    embedding_version: str = "v1",
) -> PackedRagContext:
    """Run Vector Search then assemble packed RAG context."""

    cfg = config or RagConfig()
    query = build_retrieval_query(incident)
    filters = build_retrieval_filters(
        incident,
        prefer_approved_only=cfg.prefer_approved_only,
        embedding_version=embedding_version,
    )
    raw_hits = client.similarity_search(query, top_k=cfg.fetch_k, filters=filters)
    hits: list[dict[str, Any]] = []
    for hit in raw_hits:
        if hasattr(hit, "as_dict"):
            hits.append(hit.as_dict())
        elif isinstance(hit, dict):
            hits.append(hit)
        else:
            hits.append(dict(hit))
    return assemble_rag_context_from_hits(
        incident,
        hits,
        config=cfg,
        embedding_version=embedding_version,
    )
