"""RAG contracts — versions, budgets, and ranking defaults."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

RETRIEVER_VERSION: Final[str] = "rag-v1"
DEFAULT_TOP_K: Final[int] = 8
DEFAULT_PACK_CHAR_BUDGET: Final[int] = 6000
DEFAULT_SNIPPET_CHARS: Final[int] = 500

# Higher is better when breaking score ties / boosting.
SOURCE_TYPE_BOOST: Final[dict[str, float]] = {
    "knowledge_base": 1.15,
    "historical_rca": 1.05,
}


@dataclass(frozen=True, slots=True)
class RagConfig:
    """Runtime configuration for retrieval-augmented context assembly."""

    top_k: int = DEFAULT_TOP_K
    fetch_k: int = 20
    pack_char_budget: int = DEFAULT_PACK_CHAR_BUDGET
    snippet_chars: int = DEFAULT_SNIPPET_CHARS
    retriever_version: str = RETRIEVER_VERSION
    prefer_approved_only: bool = True
    diversify_by_source_id: bool = True

    def __post_init__(self) -> None:
        if self.top_k <= 0:
            raise ValueError("top_k must be > 0")
        if self.fetch_k < self.top_k:
            raise ValueError("fetch_k must be >= top_k")
        if self.pack_char_budget <= 0:
            raise ValueError("pack_char_budget must be > 0")
        if self.snippet_chars <= 0:
            raise ValueError("snippet_chars must be > 0")
