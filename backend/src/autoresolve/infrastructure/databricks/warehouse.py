"""Databricks SQL Warehouse client adapter (connection patterns).

Full query methods for incidents land with Phase 13. Phase 4 establishes
configuration mapping from app Settings → warehouse connection params.
"""

from __future__ import annotations

from dataclasses import dataclass

from autoresolve.core.config import Settings


@dataclass(frozen=True, slots=True)
class WarehouseSettings:
    """Subset of settings required to talk to a SQL Warehouse."""

    host: str
    token: str
    warehouse_id: str
    catalog: str
    http_path: str | None = None

    @classmethod
    def from_app_settings(cls, settings: Settings) -> WarehouseSettings:
        """Map application settings to warehouse settings.

        Raises:
            ValueError: if required Databricks settings are missing.
        """

        if not settings.databricks_host or not settings.databricks_token:
            raise ValueError("DATABRICKS_HOST and DATABRICKS_TOKEN are required")
        if not settings.databricks_warehouse_id:
            raise ValueError("DATABRICKS_WAREHOUSE_ID is required")
        return cls(
            host=settings.databricks_host,
            token=settings.databricks_token,
            warehouse_id=settings.databricks_warehouse_id,
            catalog=settings.databricks_catalog,
            http_path=settings.databricks_http_path,
        )

    @property
    def server_hostname(self) -> str:
        host = self.host.strip().rstrip("/")
        if host.startswith("https://"):
            return host.removeprefix("https://")
        if host.startswith("http://"):
            return host.removeprefix("http://")
        return host

    @property
    def resolved_http_path(self) -> str:
        if self.http_path:
            return self.http_path
        return f"/sql/1.0/warehouses/{self.warehouse_id}"

    def connect_kwargs(self) -> dict[str, str]:
        """Kwargs for ``databricks.sql.connect``."""

        return {
            "server_hostname": self.server_hostname,
            "http_path": self.resolved_http_path,
            "access_token": self.token,
            "catalog": self.catalog,
        }
