"""Gold corpus embeddings — chunking, versioning, incremental jobs."""

from autoresolve_dbx.embeddings.contracts import EmbeddingJobConfig
from autoresolve_dbx.embeddings.embedder import HashEmbedder, MosaicAIEmbedder
from autoresolve_dbx.embeddings.job import EmbeddingJobResult, run_embedding_job, run_embedding_job_spark

__all__ = [
    "EmbeddingJobConfig",
    "EmbeddingJobResult",
    "HashEmbedder",
    "MosaicAIEmbedder",
    "run_embedding_job",
    "run_embedding_job_spark",
]
