"""Domain value objects for LLM diagnosis."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class DiagnosisIncidentInput:
    """Incident fields accepted by the diagnosis application service."""

    incident_id: str
    service_id: str
    environment: str
    title: str | None = None
    summary: str | None = None
    severity: str | None = None
    signal_summaries: tuple[str, ...] = ()
    diagnosis_id: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "incident_id": self.incident_id,
            "service_id": self.service_id,
            "environment": self.environment,
            "title": self.title,
            "summary": self.summary,
            "severity": self.severity,
            "signal_summaries": list(self.signal_summaries),
            "diagnosis_id": self.diagnosis_id,
        }
