"""Embedding providers — deterministic local + Mosaic AI / serving endpoint adapter."""

from __future__ import annotations

import hashlib
import math
import os
from typing import Any, Protocol, runtime_checkable

from autoresolve_dbx.embeddings.contracts import EmbeddingJobConfig


@runtime_checkable
class Embedder(Protocol):
    """Port for text embedding backends."""

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Return one dense vector per input text."""


class HashEmbedder:
    """Deterministic pseudo-embedder for unit tests and offline dry-runs."""

    def __init__(self, dim: int) -> None:
        if dim <= 0:
            raise ValueError("dim must be > 0")
        self._dim = dim

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(text) for text in texts]

    def _embed_one(self, text: str) -> list[float]:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        values: list[float] = []
        seed = digest
        while len(values) < self._dim:
            for i in range(0, len(seed), 4):
                if len(values) >= self._dim:
                    break
                n = int.from_bytes(seed[i : i + 4], "big", signed=False)
                values.append((n / 0xFFFFFFFF) * 2.0 - 1.0)
            seed = hashlib.sha256(seed).digest()
        norm = math.sqrt(sum(v * v for v in values)) or 1.0
        return [v / norm for v in values]


class MosaicAIEmbedder:
    """HTTP embedder for Databricks Model Serving / Mosaic AI embedding endpoints.

    Requires ``httpx`` at runtime plus ``DATABRICKS_HOST`` / ``DATABRICKS_TOKEN``.
    """

    def __init__(
        self,
        *,
        host: str,
        token: str,
        endpoint_name: str,
        dim: int,
        timeout_seconds: float = 60.0,
    ) -> None:
        self._host = host.rstrip("/")
        self._token = token
        self._endpoint_name = endpoint_name
        self._dim = dim
        self._timeout = timeout_seconds

    @classmethod
    def from_env(cls, config: EmbeddingJobConfig) -> MosaicAIEmbedder:
        host = os.getenv("DATABRICKS_HOST")
        token = os.getenv("DATABRICKS_TOKEN")
        if not host or not token:
            raise ValueError("DATABRICKS_HOST and DATABRICKS_TOKEN are required for MosaicAIEmbedder")
        endpoint = os.getenv("EMBEDDING_ENDPOINT", config.embedding_model)
        return cls(host=host, token=token, endpoint_name=endpoint, dim=config.embedding_dim)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        try:
            import httpx
        except ImportError as exc:  # pragma: no cover
            raise ImportError("httpx is required for MosaicAIEmbedder") from exc

        url = f"{self._host}/serving-endpoints/{self._endpoint_name}/invocations"
        headers = {
            "Authorization": f"Bearer {self._token}",
            "Content-Type": "application/json",
        }
        payloads: list[dict[str, Any]] = [
            {"input": texts},
            {"dataframe_records": [{"text": t} for t in texts]},
        ]
        last_error: Exception | None = None
        with httpx.Client(timeout=self._timeout) as client:
            for payload in payloads:
                try:
                    response = client.post(url, headers=headers, json=payload)
                    response.raise_for_status()
                    return self._parse_response(response.json(), expected=len(texts))
                except Exception as exc:  # noqa: BLE001
                    last_error = exc
        raise RuntimeError(f"embedding endpoint failed: {last_error}")

    def _parse_response(self, data: Any, *, expected: int) -> list[list[float]]:
        if isinstance(data, dict) and "data" in data:
            vectors = [list(map(float, item["embedding"])) for item in data["data"]]
        elif isinstance(data, dict) and "predictions" in data:
            preds = data["predictions"]
            if preds and isinstance(preds[0], dict) and "embedding" in preds[0]:
                vectors = [list(map(float, p["embedding"])) for p in preds]
            else:
                vectors = [list(map(float, p)) for p in preds]
        elif isinstance(data, list):
            vectors = [list(map(float, row)) for row in data]
        else:
            raise ValueError("unrecognized embedding response shape")

        if len(vectors) != expected:
            raise ValueError(f"expected {expected} vectors, got {len(vectors)}")
        for vec in vectors:
            if len(vec) != self._dim:
                raise ValueError(f"expected dim={self._dim}, got {len(vec)}")
        return vectors


def resolve_embedder(config: EmbeddingJobConfig, *, prefer_http: bool = False) -> Embedder:
    """Choose HTTP Mosaic embedder when forced/configured; else hash embedder."""

    backend = os.getenv("EMBEDDING_BACKEND", "").lower()
    if prefer_http or backend == "mosaic":
        return MosaicAIEmbedder.from_env(config)
    return HashEmbedder(config.embedding_dim)
