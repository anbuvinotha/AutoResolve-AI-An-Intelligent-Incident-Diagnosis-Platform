"""Databricks Vector Search helpers — filters, clients, sync."""

from autoresolve_dbx.vector_search.client import (
    DatabricksVectorSearchClient,
    InMemoryVectorSearchClient,
    SearchHit,
)
from autoresolve_dbx.vector_search.contracts import (
    RetrievalFilters,
    VectorSearchIndexConfig,
    VectorSearchSyncConfig,
)
from autoresolve_dbx.vector_search.filters import compile_filter_expression, compile_filters
from autoresolve_dbx.vector_search.sync import (
    VectorSearchSyncResult,
    run_vector_search_sync,
    run_vector_search_sync_spark,
)

__all__ = [
    "DatabricksVectorSearchClient",
    "InMemoryVectorSearchClient",
    "RetrievalFilters",
    "SearchHit",
    "VectorSearchIndexConfig",
    "VectorSearchSyncConfig",
    "VectorSearchSyncResult",
    "compile_filter_expression",
    "compile_filters",
    "run_vector_search_sync",
    "run_vector_search_sync_spark",
]
