"""Correlation of Silver signals around alert anchors (Spark-free)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Iterable

from autoresolve_dbx.silver.contracts import DEFAULT_ANCHOR_SEVERITIES, DOMAIN_TO_SIGNAL_TYPE
from autoresolve_dbx.silver.normalize import NormalizedSignal


@dataclass(frozen=True, slots=True)
class CorrelatedSignalRow:
    """One related-signal edge around an alert anchor."""

    correlation_key: str
    anchor_signal_id: str
    anchor_alert_id: str | None
    service_id: str
    environment: str
    window_start: datetime
    window_end: datetime
    related_signal_id: str
    related_signal_type: str
    related_event_time: datetime
    severity: str | None
    summary: str | None
    batch_id: str
    processed_at: datetime

    def as_row(self) -> dict[str, object]:
        return {
            "correlation_key": self.correlation_key,
            "anchor_signal_id": self.anchor_signal_id,
            "anchor_alert_id": self.anchor_alert_id,
            "service_id": self.service_id,
            "environment": self.environment,
            "window_start": self.window_start,
            "window_end": self.window_end,
            "related_signal_id": self.related_signal_id,
            "related_signal_type": self.related_signal_type,
            "related_event_time": self.related_event_time,
            "severity": self.severity,
            "summary": self.summary,
            "_batch_id": self.batch_id,
            "_processed_at": self.processed_at,
        }


def correlation_key(service_id: str, environment: str, anchor_signal_id: str) -> str:
    """Build a stable correlation key for an anchor."""

    return f"{service_id}|{environment}|{anchor_signal_id}"


def in_window(event_time: datetime, start: datetime, end: datetime) -> bool:
    """Inclusive window membership with UTC normalization."""

    def _aware(dt: datetime) -> datetime:
        return dt if dt.tzinfo else dt.replace(tzinfo=UTC)

    et, s, e = _aware(event_time), _aware(start), _aware(end)
    return s <= et <= e


def is_anchor_alert(
    signal: NormalizedSignal,
    *,
    anchor_severities: frozenset[str] = DEFAULT_ANCHOR_SEVERITIES,
) -> bool:
    """Return True when signal can act as a correlation anchor."""

    return signal.domain == "alerts" and (signal.severity or "unknown") in anchor_severities


def signals_match_keys(anchor: NormalizedSignal, other: NormalizedSignal) -> bool:
    """Match on service/env; prefer shared trace/correlation ids when present."""

    if anchor.service_id != other.service_id or anchor.environment != other.environment:
        return False
    if anchor.trace_id and other.trace_id:
        return anchor.trace_id == other.trace_id
    if anchor.correlation_id and other.correlation_id:
        return anchor.correlation_id == other.correlation_id
    return True


def summarize_signal(signal: NormalizedSignal) -> str | None:
    """Short summary for correlated_signals.summary."""

    if signal.domain == "logs":
        return signal.message
    if signal.domain == "metrics":
        return f"{signal.metric_name}={signal.metric_value}"
    if signal.domain == "alerts":
        return signal.title
    if signal.domain == "deployments":
        return f"{signal.deploy_id}:{signal.version}"
    return None


def correlate_signals(
    signals: Iterable[NormalizedSignal],
    *,
    window_minutes: int = 15,
    anchor_severities: frozenset[str] = DEFAULT_ANCHOR_SEVERITIES,
    batch_id: str,
    processed_at: datetime | None = None,
) -> list[CorrelatedSignalRow]:
    """Correlate related signals to alert anchors within ±window_minutes."""

    items = list(signals)
    anchors = [s for s in items if is_anchor_alert(s, anchor_severities=anchor_severities)]
    now = processed_at or datetime.now(tz=UTC)
    delta = timedelta(minutes=window_minutes)
    rows: list[CorrelatedSignalRow] = []

    for anchor in anchors:
        start = anchor.event_time - delta
        end = anchor.event_time + delta
        key = correlation_key(anchor.service_id, anchor.environment, anchor.signal_id)
        for other in items:
            if other.signal_id == anchor.signal_id:
                continue
            if not signals_match_keys(anchor, other):
                continue
            if not in_window(other.event_time, start, end):
                continue
            rows.append(
                CorrelatedSignalRow(
                    correlation_key=key,
                    anchor_signal_id=anchor.signal_id,
                    anchor_alert_id=anchor.alert_id,
                    service_id=anchor.service_id,
                    environment=anchor.environment,
                    window_start=start,
                    window_end=end,
                    related_signal_id=other.signal_id,
                    related_signal_type=DOMAIN_TO_SIGNAL_TYPE[other.domain],
                    related_event_time=other.event_time,
                    severity=other.severity,
                    summary=summarize_signal(other),
                    batch_id=batch_id,
                    processed_at=now,
                )
            )
    return rows
