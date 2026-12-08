"""Unit tests for Databricks warehouse settings mapping."""

from __future__ import annotations

import pytest

from autoresolve.core.config import Settings
from autoresolve.infrastructure.databricks import WarehouseSettings


def test_warehouse_settings_from_app_settings() -> None:
    settings = Settings(
        DATABRICKS_HOST="https://adb-123.azuredatabricks.net",
        DATABRICKS_TOKEN="token",
        DATABRICKS_WAREHOUSE_ID="wh-1",
        DATABRICKS_CATALOG="autoresolve_dev",
    )
    wh = WarehouseSettings.from_app_settings(settings)
    kwargs = wh.connect_kwargs()
    assert kwargs["server_hostname"] == "adb-123.azuredatabricks.net"
    assert kwargs["http_path"] == "/sql/1.0/warehouses/wh-1"
    assert kwargs["catalog"] == "autoresolve_dev"


def test_warehouse_settings_requires_host_token() -> None:
    settings = Settings(DATABRICKS_WAREHOUSE_ID="wh-1")
    with pytest.raises(ValueError, match="DATABRICKS_HOST"):
        WarehouseSettings.from_app_settings(settings)
