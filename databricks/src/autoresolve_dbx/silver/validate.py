"""Validation / expectation helpers for Silver."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from autoresolve_dbx.silver.contracts import SilverTransformConfig
from autoresolve_dbx.silver.normalize import BronzeRow, NormalizedSignal, normalize_bronze_row

ExpectationFn = Callable[[NormalizedSignal], str | None]


@dataclass(frozen=True, slots=True)
class ExpectationResult:
    """Outcome of validating one bronze row."""

    ok: bool
    signal: NormalizedSignal | None
    reason_code: str | None
    reason_detail: str | None


def expect_service_id(signal: NormalizedSignal) -> str | None:
    return None if signal.service_id else "missing_service_id"


def expect_environment(signal: NormalizedSignal) -> str | None:
    return None if signal.environment else "missing_environment"


def expect_event_time(signal: NormalizedSignal) -> str | None:
    return None if signal.event_time is not None else "invalid_event_time"


DEFAULT_EXPECTATIONS: tuple[ExpectationFn, ...] = (
    expect_service_id,
    expect_environment,
    expect_event_time,
)


def validate_bronze_row(
    domain: str,
    row: BronzeRow,
    config: SilverTransformConfig,
    *,
    expectations: tuple[ExpectationFn, ...] = DEFAULT_EXPECTATIONS,
) -> ExpectationResult:
    """Normalize + run expectations; quarantine on failure."""

    try:
        signal = normalize_bronze_row(
            domain,
            row,
            allow_default_environment=config.allow_default_environment,
            default_environment=config.default_environment,
        )
    except ValueError as exc:
        return ExpectationResult(
            ok=False,
            signal=None,
            reason_code=str(exc),
            reason_detail=f"normalize_failed:{exc}",
        )

    for rule in expectations:
        reason = rule(signal)
        if reason:
            return ExpectationResult(
                ok=False,
                signal=signal,
                reason_code=reason,
                reason_detail=f"expectation_failed:{reason}",
            )
    return ExpectationResult(ok=True, signal=signal, reason_code=None, reason_detail=None)


def expectation_catalog() -> list[dict[str, Any]]:
    """Declarative expectation catalog for docs / DLT wiring."""

    return [
        {
            "name": "service_id_present",
            "constraint": "service_id IS NOT NULL AND length(service_id) > 0",
            "action": "quarantine",
            "reason_code": "missing_service_id",
        },
        {
            "name": "environment_present",
            "constraint": "environment IS NOT NULL AND length(environment) > 0",
            "action": "quarantine",
            "reason_code": "missing_environment",
        },
        {
            "name": "event_time_present",
            "constraint": "event_time IS NOT NULL",
            "action": "quarantine",
            "reason_code": "invalid_event_time",
        },
        {
            "name": "alert_severity_known",
            "constraint": "severity IN ('critical','high','medium','low','info')",
            "applies_to": "normalized_alerts",
            "action": "quarantine",
            "reason_code": "invalid_severity",
        },
    ]
