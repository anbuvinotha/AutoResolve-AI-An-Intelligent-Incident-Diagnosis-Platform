"""Bronze source registry and column contracts."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from autoresolve_dbx.uc_ddl import LANDING_SUBDIRS


@dataclass(frozen=True, slots=True)
class BronzeSource:
    """One Auto Loader source domain mapped to a Bronze table."""

    domain: str
    table: str
    default_source_system: str
    description: str


BRONZE_SOURCES: Final[dict[str, BronzeSource]] = {
    "logs": BronzeSource(
        domain="logs",
        table="raw_logs",
        default_source_system="logs_export",
        description="Application, platform, and job logs",
    ),
    "metrics": BronzeSource(
        domain="metrics",
        table="raw_metrics",
        default_source_system="metrics_export",
        description="Operational metrics payloads",
    ),
    "alerts": BronzeSource(
        domain="alerts",
        table="raw_alerts",
        default_source_system="alerts_export",
        description="Monitoring / paging alert exports",
    ),
    "deployments": BronzeSource(
        domain="deployments",
        table="raw_deployment_events",
        default_source_system="deployments_export",
        description="CI/CD deployment and change events",
    ),
}

BRONZE_COLUMNS: Final[tuple[str, ...]] = (
    "raw_payload",
    "_ingested_at",
    "_source_system",
    "_source_file",
    "_batch_id",
)

QUARANTINE_TABLE: Final[str] = "bronze_quarantine_files"
QUARANTINE_SCHEMA: Final[str] = "ops"


def get_bronze_source(domain: str) -> BronzeSource:
    """Return BronzeSource for a landing domain."""

    key = domain.strip().lower()
    if key not in BRONZE_SOURCES:
        raise ValueError(
            f"unsupported bronze domain '{domain}'; allowed={sorted(BRONZE_SOURCES)}"
        )
    if key not in LANDING_SUBDIRS:
        raise ValueError(f"domain '{key}' missing from landing subdirs")
    return BRONZE_SOURCES[key]


def all_bronze_domains() -> tuple[str, ...]:
    """Return ordered bronze domains."""

    return tuple(BRONZE_SOURCES.keys())
