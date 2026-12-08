"""Domain value objects for RAG context assembly."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class RagIncidentInput:
    """Incident fields accepted by the application RAG service."""

    incident_id: str
    service_id: str
    environment: str
    title: str | None = None
    summary: str | None = None
    severity: str | None = None
    signal_summaries: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return {
            "incident_id": self.incident_id,
            "service_id": self.service_id,
            "environment": self.environment,
            "title": self.title,
            "summary": self.summary,
            "severity": self.severity,
            "signal_summaries": list(self.signal_summaries),
        }
