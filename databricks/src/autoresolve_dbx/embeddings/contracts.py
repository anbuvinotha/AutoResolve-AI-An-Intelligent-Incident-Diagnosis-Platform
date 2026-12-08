"""Embedding job configuration and defaults."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

DEFAULT_JOB_NAME: Final[str] = "embed_gold_corpus"
DEFAULT_EMBEDDING_MODEL: Final[str] = "databricks-gte-large-en"
DEFAULT_EMBEDDING_VERSION: Final[str] = "v1"
DEFAULT_EMBEDDING_DIM: Final[int] = 1024
DEFAULT_CHUNK_SIZE: Final[int] = 800
DEFAULT_CHUNK_OVERLAP: Final[int] = 120
DEFAULT_MIN_RCA_CONFIDENCE: Final[float] = 0.7

SOURCE_KNOWLEDGE: Final[str] = "knowledge_base"
SOURCE_RCA: Final[str] = "historical_rca"


@dataclass(frozen=True, slots=True)
class EmbeddingJobConfig:
    """Runtime configuration for Gold corpus embedding."""

    env: str
    job_name: str = DEFAULT_JOB_NAME
    embedding_model: str = DEFAULT_EMBEDDING_MODEL
    embedding_version: str = DEFAULT_EMBEDDING_VERSION
    embedding_dim: int = DEFAULT_EMBEDDING_DIM
    chunk_size: int = DEFAULT_CHUNK_SIZE
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP
    min_rca_confidence: float = DEFAULT_MIN_RCA_CONFIDENCE
    include_knowledge: bool = True
    include_rca: bool = True
    force_full_reembed: bool = False

    def __post_init__(self) -> None:
        if self.embedding_dim <= 0:
            raise ValueError("embedding_dim must be > 0")
        if self.chunk_size <= 0:
            raise ValueError("chunk_size must be > 0")
        if self.chunk_overlap < 0 or self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be >= 0 and < chunk_size")
        if not 0 <= self.min_rca_confidence <= 1:
            raise ValueError("min_rca_confidence must be between 0 and 1")
