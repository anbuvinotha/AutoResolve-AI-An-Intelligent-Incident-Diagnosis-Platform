"""Build Gold incident_summary rows from Silver correlation inputs (Spark-free)."""

from __future__ import annotations

import json
import uuid
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Iterable


def map_alert_status_to_incident(status: str | None) -> str:
    """Map free-form alert status to incident lifecycle status."""

    if not status:
        return "open"
    key = status.strip().lower()
    if key in {"resolved", "closed", "recovered", "ok"}:
        return "resolved"
    if key in {"acknowledged", "ack", "mitigating", "investigating", "pending"}:
        return "mitigating"
    return "open"


def stable_incident_id(service_id: str, environment: str, anchor_signal_id: str) -> str:
    """Deterministic UUID5 for idempotent Gold publishes."""

    material = f"autoresolve:{service_id}:{environment}:{anchor_signal_id}"
    return str(uuid.uuid5(uuid.NAMESPACE_URL, material))


@dataclass(frozen=True, slots=True)
class IncidentDraft:
    """Intermediate incident aggregate before table projection."""

    incident_id: str
    service_id: str
    environment: str
    severity: str
    status: str
    title: str | None
    summary: str | None
    anchor_alert_id: str | None
    anchor_signal_id: str
    correlation_key: str
    window_start: datetime
    window_end: datetime
    opened_at: datetime
    updated_at: datetime
    resolved_at: datetime | None
    related_log_count: int
    related_metric_count: int
    related_deployment_count: int
    related_alert_count: int
    related_signal_ids: list[str]
    signal_summaries: list[str]
    batch_id: str
    processed_at: datetime

    def as_row(self) -> dict[str, Any]:
        return {
            "incident_id": self.incident_id,
            "service_id": self.service_id,
            "environment": self.environment,
            "severity": self.severity,
            "status": self.status,
            "title": self.title,
            "summary": self.summary,
            "anchor_alert_id": self.anchor_alert_id,
            "anchor_signal_id": self.anchor_signal_id,
            "correlation_key": self.correlation_key,
            "window_start": self.window_start,
            "window_end": self.window_end,
            "opened_at": self.opened_at,
            "updated_at": self.updated_at,
            "resolved_at": self.resolved_at,
            "related_log_count": self.related_log_count,
            "related_metric_count": self.related_metric_count,
            "related_deployment_count": self.related_deployment_count,
            "related_alert_count": self.related_alert_count,
            "related_signal_ids": json.dumps(self.related_signal_ids),
            "signal_summaries": json.dumps(self.signal_summaries),
            "_batch_id": self.batch_id,
            "_processed_at": self.processed_at,
        }


def build_incidents_from_correlation(
    correlated_rows: Iterable[dict[str, Any]],
    alerts_by_signal_id: dict[str, dict[str, Any]],
    *,
    batch_id: str,
    processed_at: datetime | None = None,
) -> list[IncidentDraft]:
    """Aggregate Silver ``correlated_signals`` rows into Gold incidents.

    Args:
        correlated_rows: Rows shaped like ``silver.correlated_signals``.
        alerts_by_signal_id: ``normalized_alerts`` keyed by ``signal_id`` for title/status.
        batch_id: Gold publish batch id.
    """

    now = processed_at or datetime.now(tz=UTC)
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in correlated_rows:
        anchor = str(row["anchor_signal_id"])
        grouped[anchor].append(row)

    # Also create incidents for anchors that exist in alerts but have zero related edges.
    for signal_id, alert in alerts_by_signal_id.items():
        if signal_id not in grouped:
            # Synthetic empty correlation shell using alert event_time as window center.
            event_time = alert.get("event_time") or now
            if isinstance(event_time, str):
                event_time = datetime.fromisoformat(event_time.replace("Z", "+00:00"))
            grouped[signal_id] = [
                {
                    "anchor_signal_id": signal_id,
                    "anchor_alert_id": alert.get("alert_id"),
                    "service_id": alert["service_id"],
                    "environment": alert["environment"],
                    "correlation_key": f"{alert['service_id']}|{alert['environment']}|{signal_id}",
                    "window_start": event_time,
                    "window_end": event_time,
                    "related_signal_id": signal_id,
                    "related_signal_type": "alert",
                    "related_event_time": event_time,
                    "severity": alert.get("severity"),
                    "summary": alert.get("title"),
                }
            ]

    drafts: list[IncidentDraft] = []
    for anchor_signal_id, rows in grouped.items():
        head = rows[0]
        alert = alerts_by_signal_id.get(anchor_signal_id, {})
        service_id = str(head["service_id"])
        environment = str(head["environment"])
        incident_id = stable_incident_id(service_id, environment, anchor_signal_id)
        severity = str(alert.get("severity") or head.get("severity") or "unknown")
        status = map_alert_status_to_incident(alert.get("status"))
        title = alert.get("title") or head.get("summary") or f"Incident on {service_id}"

        related_ids: list[str] = []
        summaries: list[str] = []
        counts = {"log": 0, "metric": 0, "deployment": 0, "alert": 0}
        for row in rows:
            rid = str(row["related_signal_id"])
            if rid != anchor_signal_id:
                related_ids.append(rid)
            rtype = str(row.get("related_signal_type") or "log")
            if rtype in counts and rid != anchor_signal_id:
                counts[rtype] += 1
            summary = row.get("summary")
            if summary:
                summaries.append(str(summary))

        window_start = min(r["window_start"] for r in rows)
        window_end = max(r["window_end"] for r in rows)
        opened_at = window_start if isinstance(window_start, datetime) else now
        resolved_at = opened_at if status == "resolved" else None

        drafts.append(
            IncidentDraft(
                incident_id=incident_id,
                service_id=service_id,
                environment=environment,
                severity=severity,
                status=status,
                title=str(title) if title else None,
                summary=(
                    f"{title}; related_signals={len(related_ids)}; "
                    f"window={opened_at.isoformat()}..{window_end}"
                ),
                anchor_alert_id=alert.get("alert_id") or head.get("anchor_alert_id"),
                anchor_signal_id=anchor_signal_id,
                correlation_key=str(head.get("correlation_key")),
                window_start=window_start,
                window_end=window_end,
                opened_at=opened_at,
                updated_at=now,
                resolved_at=resolved_at,
                related_log_count=counts["log"],
                related_metric_count=counts["metric"],
                related_deployment_count=counts["deployment"],
                related_alert_count=counts["alert"],
                related_signal_ids=sorted(set(related_ids)),
                signal_summaries=summaries[:20],
                batch_id=batch_id,
                processed_at=now,
            )
        )
    return drafts
