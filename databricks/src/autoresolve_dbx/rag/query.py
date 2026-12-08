"""Build retrieval queries and metadata filters from incident context."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class IncidentContext:
    """Minimal incident fields required for RAG retrieval."""

    incident_id: str
    service_id: str
    environment: str
    title: str | None = None
    summary: str | None = None
    severity: str | None = None
    signal_summaries: list[str] | None = None

    def __post_init__(self) -> None:
        if not self.incident_id.strip():
            raise ValueError("incident_id is required")
        if not self.service_id.strip():
            raise ValueError("service_id is required")
        if not self.environment.strip():
            raise ValueError("environment is required")


def build_retrieval_query(incident: IncidentContext) -> str:
    """Compose a dense retrieval query from incident fields."""

    parts: list[str] = [
        f"service:{incident.service_id}",
        f"environment:{incident.environment}",
    ]
    if incident.severity:
        parts.append(f"severity:{incident.severity}")
    if incident.title:
        parts.append(incident.title.strip())
    if incident.summary:
        parts.append(incident.summary.strip())
    if incident.signal_summaries:
        parts.extend(s.strip() for s in incident.signal_summaries if s and s.strip())
    query = " | ".join(parts)
    if not query.strip():
        raise ValueError("unable to build retrieval query from incident context")
    return query


def build_retrieval_filters(
    incident: IncidentContext,
    *,
    prefer_approved_only: bool = True,
    embedding_version: str = "v1",
    include_severity: bool = False,
) -> dict[str, Any]:
    """Default metadata filters for Vector Search."""

    filters: dict[str, Any] = {
        "service_id": incident.service_id,
        "environment": incident.environment,
        "embedding_version": embedding_version,
    }
    if prefer_approved_only:
        filters["approved"] = True
    if include_severity and incident.severity:
        filters["severity"] = incident.severity
    return filters
