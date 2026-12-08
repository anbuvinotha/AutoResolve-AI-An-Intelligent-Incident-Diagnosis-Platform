"""Silver table names, enums, and configuration defaults."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

SEVERITIES: Final[frozenset[str]] = frozenset(
    {"critical", "high", "medium", "low", "info", "unknown"}
)

DEFAULT_ANCHOR_SEVERITIES: Final[frozenset[str]] = frozenset({"critical", "high"})

SIGNAL_TYPES: Final[tuple[str, ...]] = ("log", "metric", "alert", "deployment")

BRONZE_TO_SILVER: Final[dict[str, str]] = {
    "raw_logs": "normalized_logs",
    "raw_metrics": "normalized_metrics",
    "raw_alerts": "normalized_alerts",
    "raw_deployment_events": "deployment_events",
}

DOMAIN_TO_BRONZE_TABLE: Final[dict[str, str]] = {
    "logs": "raw_logs",
    "metrics": "raw_metrics",
    "alerts": "raw_alerts",
    "deployments": "raw_deployment_events",
}

DOMAIN_TO_SIGNAL_TYPE: Final[dict[str, str]] = {
    "logs": "log",
    "metrics": "metric",
    "alerts": "alert",
    "deployments": "deployment",
}


@dataclass(frozen=True, slots=True)
class SilverTransformConfig:
    """Runtime configuration for Silver transforms."""

    env: str
    correlation_window_minutes: int = 15
    anchor_severities: frozenset[str] = DEFAULT_ANCHOR_SEVERITIES
    allow_default_environment: bool = True
    default_environment: str = "unknown"

    def __post_init__(self) -> None:
        if self.correlation_window_minutes <= 0:
            raise ValueError("correlation_window_minutes must be > 0")
        unknown = set(self.anchor_severities) - SEVERITIES
        if unknown:
            raise ValueError(f"invalid anchor severities: {sorted(unknown)}")


def silver_tables() -> tuple[str, ...]:
    """Return Silver curated table names."""

    return (
        "normalized_logs",
        "normalized_metrics",
        "normalized_alerts",
        "deployment_events",
        "correlated_signals",
        "data_quality_quarantine",
    )
