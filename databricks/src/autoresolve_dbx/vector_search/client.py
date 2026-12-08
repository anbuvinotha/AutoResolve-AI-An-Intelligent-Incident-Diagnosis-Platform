"""Vector Search query clients — in-memory (offline) and Databricks adapter."""

from __future__ import annotations

import math
import os
from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

from autoresolve_dbx.embeddings.embedder import Embedder, HashEmbedder
from autoresolve_dbx.vector_search.contracts import VectorSearchIndexConfig
from autoresolve_dbx.vector_search.filters import compile_filter_expression, compile_filters


@dataclass(frozen=True, slots=True)
class SearchHit:
    """One similarity search hit."""

    doc_id: str
    score: float
    text: str
    metadata: dict[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return {
            "doc_id": self.doc_id,
            "score": self.score,
            "text": self.text,
            "metadata": self.metadata,
        }


@runtime_checkable
class VectorSearchClient(Protocol):
    def similarity_search(
        self,
        query_text: str,
        *,
        top_k: int = 5,
        filters: dict[str, Any] | None = None,
    ) -> list[SearchHit]:
        """Return ranked hits for query_text."""


def _cosine(a: list[float], b: list[float]) -> float:
    if len(a) != len(b) or not a:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


def _matches_filters(row: dict[str, Any], filters: dict[str, object]) -> bool:
    for key, expected in filters.items():
        actual = row.get(key)
        if actual != expected:
            return False
    return True


class InMemoryVectorSearchClient:
    """Offline Vector Search stand-in over embedding document rows."""

    def __init__(
        self,
        documents: list[dict[str, Any]],
        *,
        embedder: Embedder | None = None,
        embedding_dim: int = 1024,
    ) -> None:
        self._documents = [d for d in documents if d.get("embedding")]
        self._embedder = embedder or HashEmbedder(embedding_dim)

    def similarity_search(
        self,
        query_text: str,
        *,
        top_k: int = 5,
        filters: dict[str, Any] | None = None,
    ) -> list[SearchHit]:
        if top_k <= 0:
            raise ValueError("top_k must be > 0")
        compiled = compile_filters(filters)
        query_vec = self._embedder.embed_texts([query_text])[0]
        scored: list[SearchHit] = []
        for row in self._documents:
            if not _matches_filters(row, compiled):
                continue
            score = _cosine(query_vec, list(map(float, row["embedding"])))
            metadata = {
                k: row.get(k)
                for k in (
                    "source_type",
                    "source_id",
                    "service_id",
                    "environment",
                    "severity",
                    "approved",
                    "incident_id",
                    "embedding_version",
                    "chunk_index",
                )
            }
            scored.append(
                SearchHit(
                    doc_id=str(row["doc_id"]),
                    score=score,
                    text=str(row.get("text") or ""),
                    metadata=metadata,
                )
            )
        scored.sort(key=lambda h: h.score, reverse=True)
        return scored[:top_k]


class DatabricksVectorSearchClient:
    """Adapter over Databricks Vector Search SDK / REST.

    Uses ``databricks-vectorsearch`` when installed. Falls back to raising a clear
    error if the SDK is unavailable.
    """

    def __init__(
        self,
        *,
        index_config: VectorSearchIndexConfig,
        host: str | None = None,
        token: str | None = None,
    ) -> None:
        self._index_config = index_config
        self._host = (host or os.getenv("DATABRICKS_HOST") or "").rstrip("/")
        self._token = token or os.getenv("DATABRICKS_TOKEN") or ""
        if not self._host or not self._token:
            raise ValueError("DATABRICKS_HOST and DATABRICKS_TOKEN are required")

    def similarity_search(
        self,
        query_text: str,
        *,
        top_k: int = 5,
        filters: dict[str, Any] | None = None,
    ) -> list[SearchHit]:
        try:
            from databricks.vector_search.client import VectorSearchClient
        except ImportError as exc:  # pragma: no cover
            raise ImportError(
                "databricks-vectorsearch is required for DatabricksVectorSearchClient"
            ) from exc

        compiled = compile_filters(filters)
        filter_expr = compile_filter_expression(compiled)
        client = VectorSearchClient(workspace_url=self._host, personal_access_token=self._token)
        index = client.get_index(
            endpoint_name=self._index_config.endpoint,
            index_name=self._index_config.name,
        )
        response = index.similarity_search(
            query_text=query_text,
            columns=["doc_id", "text", "source_type", "source_id", "service_id", "environment", "severity", "approved", "incident_id", "embedding_version", "chunk_index"],
            num_results=top_k,
            filters=compiled,
            # Some SDK versions accept query_type / filter_string alternatives.
        )
        return self._parse_sdk_response(response, filter_expr=filter_expr)

    def _parse_sdk_response(self, response: Any, *, filter_expr: str) -> list[SearchHit]:
        _ = filter_expr  # retained for debugging/logging by callers
        rows = []
        if isinstance(response, dict):
            result = response.get("result") or response
            data_array = result.get("data_array") if isinstance(result, dict) else None
            manifest_cols = None
            if isinstance(result, dict):
                manifest = result.get("manifest") or {}
                columns = manifest.get("columns") or []
                manifest_cols = [c.get("name") for c in columns if isinstance(c, dict)]
            if data_array and manifest_cols:
                for values in data_array:
                    row = dict(zip(manifest_cols, values, strict=False))
                    rows.append(row)
            elif isinstance(response.get("candidates"), list):
                rows = response["candidates"]
        elif hasattr(response, "result"):
            # Best-effort object parsing
            result = response.result
            data_array = getattr(result, "data_array", None) or []
            cols = [c.name for c in getattr(getattr(result, "manifest", None), "columns", [])]
            for values in data_array:
                rows.append(dict(zip(cols, values, strict=False)))

        hits: list[SearchHit] = []
        for row in rows:
            hits.append(
                SearchHit(
                    doc_id=str(row.get("doc_id") or row.get("primary_key") or ""),
                    score=float(row.get("score") or row.get("similarity") or 0.0),
                    text=str(row.get("text") or ""),
                    metadata={
                        k: row.get(k)
                        for k in (
                            "source_type",
                            "source_id",
                            "service_id",
                            "environment",
                            "severity",
                            "approved",
                            "incident_id",
                            "embedding_version",
                            "chunk_index",
                        )
                    },
                )
            )
        return hits
