"""Payload parsing and field normalization for Silver (Spark-free)."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from autoresolve_dbx.silver.contracts import SEVERITIES

_SERVICE_KEYS = ("service_id", "service", "serviceName", "service_name")
_ENV_KEYS = ("environment", "env", "stage")
_TIME_KEYS = ("event_time", "timestamp", "time", "@timestamp", "occurred_at", "created_at")
_TRACE_KEYS = ("trace_id", "traceId", "trace")
_CORR_KEYS = ("correlation_id", "correlationId", "correlation")
_SEVERITY_KEYS = ("severity", "level", "priority")
_STATUS_KEYS = ("status", "state")

_LEVEL_MAP = {
    "fatal": "critical",
    "critical": "critical",
    "error": "high",
    "err": "high",
    "warn": "medium",
    "warning": "medium",
    "info": "info",
    "information": "info",
    "debug": "info",
    "high": "high",
    "medium": "medium",
    "low": "low",
    "p1": "critical",
    "p2": "high",
    "p3": "medium",
    "p4": "low",
}


@dataclass(frozen=True, slots=True)
class BronzeRow:
    """Minimal bronze row view for Silver processing."""

    raw_payload: str
    ingested_at: datetime
    source_system: str
    source_file: str | None
    batch_id: str


@dataclass(frozen=True, slots=True)
class NormalizedSignal:
    """Canonical normalized signal prior to domain-specific enrichment."""

    signal_id: str
    domain: str
    service_id: str
    environment: str
    event_time: datetime
    severity: str | None
    message: str | None
    metric_name: str | None
    metric_value: float | None
    unit: str | None
    alert_id: str | None
    title: str | None
    status: str | None
    deploy_id: str | None
    version: str | None
    deploy_status: str | None
    trace_id: str | None
    correlation_id: str | None
    raw_payload: str
    bronze_source_file: str | None
    bronze_batch_id: str
    ingested_at: datetime
    processed_at: datetime


def parse_payload(raw_payload: str) -> dict[str, Any]:
    """Parse bronze payload JSON object; raise ValueError if invalid."""

    text = raw_payload.strip()
    if not text:
        raise ValueError("empty payload")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError("invalid_json") from exc
    if not isinstance(data, dict):
        raise ValueError("payload_not_object")
    return data


def _first_str(data: dict[str, Any], keys: tuple[str, ...]) -> str | None:
    for key in keys:
        value = data.get(key)
        if value is None:
            continue
        text = str(value).strip()
        if text:
            return text
    return None


def canonicalize_service_id(value: str) -> str:
    """Lowercase and collapse whitespace/underscores for service ids."""

    cleaned = re.sub(r"[\s_]+", "-", value.strip().lower())
    cleaned = re.sub(r"[^a-z0-9\-\.]", "", cleaned)
    if not cleaned:
        raise ValueError("missing_service_id")
    return cleaned


def canonicalize_environment(value: str) -> str:
    """Normalize environment aliases."""

    aliases = {
        "production": "prod",
        "prod": "prod",
        "prd": "prod",
        "staging": "staging",
        "stage": "staging",
        "stg": "staging",
        "development": "dev",
        "dev": "dev",
        "local": "local",
        "test": "test",
        "qa": "qa",
    }
    key = value.strip().lower()
    return aliases.get(key, key)


def canonicalize_severity(value: str | None) -> str:
    """Map free-form severity/level to canonical enum."""

    if value is None or not str(value).strip():
        return "unknown"
    key = str(value).strip().lower()
    mapped = _LEVEL_MAP.get(key, key)
    if mapped not in SEVERITIES:
        return "unknown"
    return mapped


def parse_event_time(data: dict[str, Any], fallback: datetime) -> datetime:
    """Parse event time from known keys; fallback to bronze ingested_at."""

    raw = _first_str(data, _TIME_KEYS)
    if raw is None:
        return fallback if fallback.tzinfo else fallback.replace(tzinfo=UTC)

    # Numeric epoch seconds/millis
    if re.fullmatch(r"\d+(\.\d+)?", raw):
        number = float(raw)
        if number > 1e12:
            number /= 1000.0
        return datetime.fromtimestamp(number, tz=UTC)

    cleaned = raw.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(cleaned)
    except ValueError as exc:
        raise ValueError("invalid_event_time") from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def build_signal_id(domain: str, batch_id: str, raw_payload: str, source_file: str | None) -> str:
    """Deterministic signal id from domain + provenance + payload."""

    material = f"{domain}|{batch_id}|{source_file or ''}|{raw_payload}".encode("utf-8")
    return hashlib.sha256(material).hexdigest()


def normalize_bronze_row(
    domain: str,
    row: BronzeRow,
    *,
    allow_default_environment: bool = True,
    default_environment: str = "unknown",
    processed_at: datetime | None = None,
) -> NormalizedSignal:
    """Normalize one bronze row into a canonical signal.

    Raises:
        ValueError: with a machine-readable reason code.
    """

    domain_key = domain.strip().lower()
    data = parse_payload(row.raw_payload)

    service_raw = _first_str(data, _SERVICE_KEYS)
    if not service_raw:
        raise ValueError("missing_service_id")
    service_id = canonicalize_service_id(service_raw)

    env_raw = _first_str(data, _ENV_KEYS)
    if not env_raw:
        if not allow_default_environment:
            raise ValueError("missing_environment")
        environment = default_environment
    else:
        environment = canonicalize_environment(env_raw)

    event_time = parse_event_time(data, row.ingested_at)
    severity = canonicalize_severity(_first_str(data, _SEVERITY_KEYS))
    now = processed_at or datetime.now(tz=UTC)

    metric_value: float | None = None
    if domain_key == "metrics":
        metric_name = _first_str(data, ("metric_name", "name", "metric"))
        if not metric_name:
            raise ValueError("missing_metric_name")
        raw_value = data.get("value", data.get("metric_value"))
        if raw_value is not None and raw_value != "":
            try:
                metric_value = float(raw_value)
            except (TypeError, ValueError) as exc:
                raise ValueError("invalid_metric_value") from exc
    else:
        metric_name = None

    if domain_key == "alerts" and severity == "unknown":
        # Alerts must resolve to a known severity after mapping attempts.
        raise ValueError("invalid_severity")

    signal_id = build_signal_id(domain_key, row.batch_id, row.raw_payload, row.source_file)

    return NormalizedSignal(
        signal_id=signal_id,
        domain=domain_key,
        service_id=service_id,
        environment=environment,
        event_time=event_time,
        severity=severity,
        message=_first_str(data, ("message", "msg", "text", "body")),
        metric_name=metric_name if domain_key == "metrics" else None,
        metric_value=metric_value,
        unit=_first_str(data, ("unit", "units")) if domain_key == "metrics" else None,
        alert_id=_first_str(data, ("alert_id", "id", "alertId")) if domain_key == "alerts" else None,
        title=_first_str(data, ("title", "summary", "name")) if domain_key == "alerts" else None,
        status=_first_str(data, _STATUS_KEYS) if domain_key == "alerts" else None,
        deploy_id=_first_str(data, ("deploy_id", "deployment_id", "id"))
        if domain_key == "deployments"
        else None,
        version=_first_str(data, ("version", "image_tag", "git_sha"))
        if domain_key == "deployments"
        else None,
        deploy_status=_first_str(data, _STATUS_KEYS) if domain_key == "deployments" else None,
        trace_id=_first_str(data, _TRACE_KEYS),
        correlation_id=_first_str(data, _CORR_KEYS),
        raw_payload=row.raw_payload,
        bronze_source_file=row.source_file,
        bronze_batch_id=row.batch_id,
        ingested_at=row.ingested_at if row.ingested_at.tzinfo else row.ingested_at.replace(tzinfo=UTC),
        processed_at=now if now.tzinfo else now.replace(tzinfo=UTC),
    )


def normalized_to_table_row(signal: NormalizedSignal) -> dict[str, Any]:
    """Project a normalized signal into the target Silver table row shape."""

    base = {
        "signal_id": signal.signal_id,
        "service_id": signal.service_id,
        "environment": signal.environment,
        "event_time": signal.event_time,
        "trace_id": signal.trace_id,
        "correlation_id": signal.correlation_id,
        "raw_payload": signal.raw_payload,
        "bronze_source_file": signal.bronze_source_file,
        "bronze_batch_id": signal.bronze_batch_id,
        "_ingested_at": signal.ingested_at,
        "_processed_at": signal.processed_at,
    }
    if signal.domain == "logs":
        return {**base, "severity": signal.severity, "message": signal.message}
    if signal.domain == "metrics":
        return {
            **base,
            "metric_name": signal.metric_name,
            "metric_value": signal.metric_value,
            "unit": signal.unit,
        }
    if signal.domain == "alerts":
        return {
            **base,
            "alert_id": signal.alert_id,
            "severity": signal.severity or "unknown",
            "title": signal.title,
            "status": signal.status,
        }
    if signal.domain == "deployments":
        return {
            **base,
            "deploy_id": signal.deploy_id,
            "version": signal.version,
            "deploy_status": signal.deploy_status,
        }
    raise ValueError(f"unsupported domain '{signal.domain}'")
