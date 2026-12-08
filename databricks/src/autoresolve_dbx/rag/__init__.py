"""Retrieval-augmented generation helpers for AutoResolve AI."""

from autoresolve_dbx.rag.contracts import RETRIEVER_VERSION, RagConfig
from autoresolve_dbx.rag.pack import PackedRagContext, assemble_rag_context_from_hits
from autoresolve_dbx.rag.query import IncidentContext, build_retrieval_query
from autoresolve_dbx.rag.service import retrieve_and_pack

__all__ = [
    "RETRIEVER_VERSION",
    "IncidentContext",
    "PackedRagContext",
    "RagConfig",
    "assemble_rag_context_from_hits",
    "build_retrieval_query",
    "retrieve_and_pack",
]
