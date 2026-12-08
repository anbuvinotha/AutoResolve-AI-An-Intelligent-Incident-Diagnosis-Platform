"""Databricks workspace / warehouse configuration from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DatabricksConfig:
    """Connection settings for SQL Warehouse and workspace APIs."""

    host: str
    token: str
    warehouse_id: str
    env: str
    catalog: str
    http_path: str | None = None

    @property
    def server_hostname(self) -> str:
        """Normalize host to hostname without scheme."""

        host = self.host.strip().rstrip("/")
        if host.startswith("https://"):
            return host.removeprefix("https://")
        if host.startswith("http://"):
            return host.removeprefix("http://")
        return host

    @property
    def resolved_http_path(self) -> str:
        """SQL Warehouse HTTP path for connectors."""

        if self.http_path:
            return self.http_path
        return f"/sql/1.0/warehouses/{self.warehouse_id}"


def load_databricks_config_from_env(
    *,
    prefix: str = "",
) -> DatabricksConfig:
    """Load Databricks config from environment.

    Recognized variables (with optional prefix, e.g. ``DATABRICKS_``):
    ``HOST``, ``TOKEN``, ``WAREHOUSE_ID``, ``CATALOG``, ``ENV``, ``HTTP_PATH``.
    When prefix is empty, also accepts ``DATABRICKS_*`` names.
    """

    def _get(*names: str) -> str | None:
        for name in names:
            value = os.getenv(name)
            if value is not None and value.strip():
                return value.strip()
        return None

    if prefix:
        host = _get(f"{prefix}HOST")
        token = _get(f"{prefix}TOKEN")
        warehouse_id = _get(f"{prefix}WAREHOUSE_ID")
        catalog = _get(f"{prefix}CATALOG")
        env = _get(f"{prefix}ENV")
        http_path = _get(f"{prefix}HTTP_PATH")
    else:
        host = _get("DATABRICKS_HOST", "HOST")
        token = _get("DATABRICKS_TOKEN", "TOKEN")
        warehouse_id = _get("DATABRICKS_WAREHOUSE_ID", "WAREHOUSE_ID")
        catalog = _get("DATABRICKS_CATALOG", "CATALOG")
        env = _get("DATABRICKS_ENV", "APP_ENV", "ENV")
        http_path = _get("DATABRICKS_HTTP_PATH", "HTTP_PATH")

    missing = [
        name
        for name, value in [
            ("DATABRICKS_HOST", host),
            ("DATABRICKS_TOKEN", token),
            ("DATABRICKS_WAREHOUSE_ID", warehouse_id),
        ]
        if not value
    ]
    if missing:
        raise ValueError(f"missing required Databricks env vars: {', '.join(missing)}")

    resolved_env = (env or "dev").lower()
    resolved_catalog = catalog or f"autoresolve_{resolved_env}"

    return DatabricksConfig(
        host=host or "",
        token=token or "",
        warehouse_id=warehouse_id or "",
        env=resolved_env,
        catalog=resolved_catalog,
        http_path=http_path,
    )
