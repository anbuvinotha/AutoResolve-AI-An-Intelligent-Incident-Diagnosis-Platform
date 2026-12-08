"""Vector Search retriever adapter implementing domain RetrieverPort."""

from __future__ import annotations

import os
from typing import Any

from autoresolve.core.config import Settings
from autoresolve.core.errors import DependencyUnavailableError


class VectorSearchRetriever:
    """Async-friendly wrapper around Vector Search clients.

    Uses an injected client in tests. Otherwise attempts a Databricks client when
    credentials exist.
    """

    def __init__(
        self,
        *,
        settings: Settings,
        client: Any | None = None,
    ) -> None:
        self._settings = settings
        self._client = client

    @classmethod
    def from_settings(
        cls,
        settings: Settings,
        *,
        client: Any | None = None,
    ) -> VectorSearchRetriever:
        return cls(settings=settings, client=client)

    def _ensure_client(self) -> Any:
        if self._client is not None:
            return self._client
        try:
            # Optional workspace dependency; may live on PYTHONPATH in Databricks jobs.
            from autoresolve_dbx.vector_search.client import (  # type: ignore[import-not-found]
                DatabricksVectorSearchClient,
            )
            from autoresolve_dbx.vector_search.contracts import (  # type: ignore[import-not-found]
                VectorSearchIndexConfig,
            )
        except ImportError as exc:
            raise DependencyUnavailableError(
                "vector search package unavailable",
                code="retriever_unavailable",
            ) from exc

        embedding_version = os.getenv("EMBEDDING_VERSION", "v1")
        dim = int(os.getenv("EMBEDDING_DIM", "1024"))
        try:
            self._client = DatabricksVectorSearchClient(
                index_config=VectorSearchIndexConfig(
                    env=self._settings.databricks_env,
                    embedding_version=embedding_version,
                    embedding_dimension=dim,
                ),
                host=self._settings.databricks_host,
                token=self._settings.databricks_token,
            )
        except Exception as exc:
            raise DependencyUnavailableError(
                f"vector search client init failed: {exc}",
                code="retriever_unavailable",
            ) from exc
        return self._client

    async def search(
        self,
        query_text: str,
        *,
        top_k: int = 5,
        filters: dict[str, object] | None = None,
    ) -> list[dict[str, object]]:
        """Execute similarity search and return serializable hits."""

        if not query_text.strip():
            raise ValueError("query_text must be non-empty")
        client = self._ensure_client()
        try:
            hits = client.similarity_search(query_text, top_k=top_k, filters=filters)
        except Exception as exc:
            raise DependencyUnavailableError(
                f"vector search query failed: {exc}",
                code="retriever_unavailable",
            ) from exc
        return [hit.as_dict() if hasattr(hit, "as_dict") else dict(hit) for hit in hits]
