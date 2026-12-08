"""Vector Search index naming and configuration."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

DEFAULT_EMBEDDING_VERSION: Final[str] = "v1"
DEFAULT_EMBEDDING_DIM: Final[int] = 1024
SUPPORTED_FILTER_KEYS: Final[frozenset[str]] = frozenset(
    {
        "service_id",
        "environment",
        "severity",
        "approved",
        "source_type",
        "embedding_version",
        "incident_id",
    }
)


def endpoint_name(env: str) -> str:
    return f"autoresolve_{env.strip().lower()}_vs_endpoint"


def index_name(env: str, *, version: str = DEFAULT_EMBEDDING_VERSION) -> str:
    return f"autoresolve_{env.strip().lower()}_incident_knowledge_{version}"


@dataclass(frozen=True, slots=True)
class VectorSearchIndexConfig:
    """Declarative config for a Delta-synced Vector Search index."""

    env: str
    embedding_version: str = DEFAULT_EMBEDDING_VERSION
    embedding_dimension: int = DEFAULT_EMBEDDING_DIM
    primary_key: str = "doc_id"
    embedding_column: str = "embedding"
    sync_mode: str = "TRIGGERED"

    @property
    def endpoint(self) -> str:
        return endpoint_name(self.env)

    @property
    def name(self) -> str:
        return index_name(self.env, version=self.embedding_version)

    @property
    def source_table(self) -> str:
        return f"autoresolve_{self.env.strip().lower()}.ai.embedding_documents"

    def as_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "endpoint_name": self.endpoint,
            "source_table": self.source_table,
            "primary_key": self.primary_key,
            "embedding_column": self.embedding_column,
            "embedding_dimension": self.embedding_dimension,
            "embedding_version": self.embedding_version,
            "sync_mode": self.sync_mode,
            "supported_filters": sorted(SUPPORTED_FILTER_KEYS),
        }


@dataclass(frozen=True, slots=True)
class VectorSearchSyncConfig:
    """Runtime sync job configuration."""

    env: str
    embedding_version: str = DEFAULT_EMBEDDING_VERSION
    embedding_dimension: int = DEFAULT_EMBEDDING_DIM
    trigger_sync: bool = True
    dry_run: bool = False


@dataclass(frozen=True, slots=True)
class RetrievalFilters:
    """Structured metadata filters for similarity search."""

    service_id: str | None = None
    environment: str | None = None
    severity: str | None = None
    approved: bool | None = True
    source_type: str | None = None
    embedding_version: str = DEFAULT_EMBEDDING_VERSION
    incident_id: str | None = None
    extra: dict[str, object] = field(default_factory=dict)

    def as_dict(self) -> dict[str, object]:
        payload: dict[str, object] = {"embedding_version": self.embedding_version}
        if self.service_id is not None:
            payload["service_id"] = self.service_id
        if self.environment is not None:
            payload["environment"] = self.environment
        if self.severity is not None:
            payload["severity"] = self.severity
        if self.approved is not None:
            payload["approved"] = self.approved
        if self.source_type is not None:
            payload["source_type"] = self.source_type
        if self.incident_id is not None:
            payload["incident_id"] = self.incident_id
        for key, value in self.extra.items():
            if key not in SUPPORTED_FILTER_KEYS:
                raise ValueError(f"unsupported filter keys: {[key]}")
            payload[key] = value
        return payload
