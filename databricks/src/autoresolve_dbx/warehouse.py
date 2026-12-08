"""SQL Warehouse connection helpers.

Uses the Databricks SQL connector when installed. Connection creation is explicit
so unit tests can validate DSN assembly without network calls.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from autoresolve_dbx.config import DatabricksConfig


@dataclass(frozen=True, slots=True)
class WarehouseConnectionParams:
    """Parameters accepted by databricks-sql-connector connect()."""

    server_hostname: str
    http_path: str
    access_token: str
    catalog: str

    def as_kwargs(self) -> dict[str, str]:
        """Return kwargs suitable for ``databricks.sql.connect``."""

        return {
            "server_hostname": self.server_hostname,
            "http_path": self.http_path,
            "access_token": self.access_token,
            "catalog": self.catalog,
        }


def build_warehouse_connection_params(config: DatabricksConfig) -> WarehouseConnectionParams:
    """Build connector parameters from config (no network I/O)."""

    if not config.warehouse_id and not config.http_path:
        raise ValueError("warehouse_id or http_path is required")
    return WarehouseConnectionParams(
        server_hostname=config.server_hostname,
        http_path=config.resolved_http_path,
        access_token=config.token,
        catalog=config.catalog,
    )


def connect_warehouse(config: DatabricksConfig) -> Any:
    """Open a Databricks SQL Warehouse connection.

    Requires ``databricks-sql-connector`` at runtime (job/cluster or API host).
    """

    try:
        from databricks import sql
    except ImportError as exc:  # pragma: no cover - exercised in environments without connector
        raise ImportError(
            "databricks-sql-connector is required to open a warehouse connection"
        ) from exc

    params = build_warehouse_connection_params(config)
    return sql.connect(**params.as_kwargs())
