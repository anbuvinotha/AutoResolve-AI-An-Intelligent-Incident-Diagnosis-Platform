"""Draft historical RCA generation for Gold (heuristic, non-LLM)."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from autoresolve_dbx.gold.incidents import IncidentDraft


@dataclass(frozen=True, slots=True)
class RcaDraft:
    """System-draft RCA row."""

    rca_id: str
    incident_id: str
    service_id: str
    environment: str
    root_cause_summary: str
    contributing_factors: list[str]
    resolution_summary: str | None
    confidence: float
    source: str
    evidence_refs: list[dict[str, str]]
    severity: str
    status: str
    created_at: datetime
    updated_at: datetime
    batch_id: str

    def as_row(self) -> dict[str, Any]:
        return {
            "rca_id": self.rca_id,
            "incident_id": self.incident_id,
            "service_id": self.service_id,
            "environment": self.environment,
            "root_cause_summary": self.root_cause_summary,
            "contributing_factors": json.dumps(self.contributing_factors),
            "resolution_summary": self.resolution_summary,
            "confidence": self.confidence,
            "source": self.source,
            "evidence_refs": json.dumps(self.evidence_refs),
            "severity": self.severity,
            "status": self.status,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "_batch_id": self.batch_id,
        }


def stable_rca_id(incident_id: str, source: str = "system_draft") -> str:
    material = f"rca:{source}:{incident_id}"
    return str(uuid.uuid5(uuid.NAMESPACE_URL, material))


def draft_confidence(incident: IncidentDraft, *, boost_at: int = 2) -> float:
    """Heuristic confidence from related evidence volume."""

    related = (
        incident.related_log_count
        + incident.related_metric_count
        + incident.related_deployment_count
        + incident.related_alert_count
    )
    base = 0.35
    if related >= boost_at:
        base += 0.2
    if incident.related_deployment_count > 0:
        base += 0.15
    if incident.severity in {"critical", "high"}:
        base += 0.1
    return round(min(base, 0.85), 2)


def build_system_draft_rca(
    incident: IncidentDraft,
    *,
    min_related_for_boost: int = 2,
    processed_at: datetime | None = None,
) -> RcaDraft:
    """Create a system_draft RCA from incident evidence summaries."""

    now = processed_at or datetime.now(tz=UTC)
    factors: list[str] = []
    if incident.related_deployment_count:
        factors.append("recent_deployment_in_window")
    if incident.related_log_count:
        factors.append("error_logs_in_window")
    if incident.related_metric_count:
        factors.append("metric_anomalies_in_window")
    if not factors:
        factors.append("alert_anchor_only")

    summaries = incident.signal_summaries or []
    evidence = [{"signal_id": sid, "type": "related"} for sid in incident.related_signal_ids[:20]]
    evidence.insert(
        0,
        {
            "signal_id": incident.anchor_signal_id,
            "type": "anchor_alert",
            "alert_id": incident.anchor_alert_id or "",
        },
    )

    root = (
        f"Draft RCA for {incident.service_id} in {incident.environment}: "
        f"{incident.title or 'incident'}. "
        f"Evidence factors={','.join(factors)}."
    )
    if summaries:
        root += f" Signals: {'; '.join(summaries[:3])}"

    resolution = None
    if incident.status == "resolved":
        resolution = "Alert marked resolved; confirm fix and retain draft for knowledge review."

    return RcaDraft(
        rca_id=stable_rca_id(incident.incident_id),
        incident_id=incident.incident_id,
        service_id=incident.service_id,
        environment=incident.environment,
        root_cause_summary=root,
        contributing_factors=factors,
        resolution_summary=resolution,
        confidence=draft_confidence(incident, boost_at=min_related_for_boost),
        source="system_draft",
        evidence_refs=evidence,
        severity=incident.severity,
        status=incident.status,
        created_at=now,
        updated_at=now,
        batch_id=incident.batch_id,
    )


def build_system_draft_rcas(
    incidents: list[IncidentDraft],
    *,
    min_related_for_boost: int = 2,
) -> list[RcaDraft]:
    return [
        build_system_draft_rca(inc, min_related_for_boost=min_related_for_boost)
        for inc in incidents
    ]
