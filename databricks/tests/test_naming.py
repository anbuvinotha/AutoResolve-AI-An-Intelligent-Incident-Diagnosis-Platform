"""Tests for Unity Catalog naming helpers."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from autoresolve_dbx.landing import all_landing_paths, landing_source_path
from autoresolve_dbx.naming import catalog_name, fq_table, fq_volume, volume_path
from autoresolve_dbx.uc_ddl import render_catalog_and_schemas_sql, render_volumes_sql
from autoresolve_dbx.warehouse import build_warehouse_connection_params
from autoresolve_dbx.config import DatabricksConfig


def test_catalog_name() -> None:
    assert catalog_name("dev") == "autoresolve_dev"


def test_fq_table() -> None:
    assert fq_table("dev", "gold", "incident_summary") == (
        "autoresolve_dev.gold.incident_summary"
    )


def test_catalog_name_rejects_blank() -> None:
    with pytest.raises(ValueError):
        catalog_name("  ")


def test_catalog_name_rejects_unknown_env() -> None:
    with pytest.raises(ValueError, match="unsupported env"):
        catalog_name("qa")


def test_fq_volume_and_path() -> None:
    assert fq_volume("dev", "bronze", "landing") == "autoresolve_dev.bronze.landing"
    assert volume_path("dev", "bronze", "landing", "logs") == (
        "/Volumes/autoresolve_dev/bronze/landing/logs"
    )


def test_landing_paths() -> None:
    paths = all_landing_paths("dev")
    assert paths["alerts"].endswith("/alerts")
    assert landing_source_path("dev", "logs").endswith("/logs")


def test_render_ddl_contains_schemas() -> None:
    sql = render_catalog_and_schemas_sql("staging")
    assert "autoresolve_staging" in sql
    assert "CREATE SCHEMA IF NOT EXISTS autoresolve_staging.gold" in sql
    vol = render_volumes_sql("staging")
    assert "autoresolve_staging.bronze.landing" in vol


def test_warehouse_params() -> None:
    cfg = DatabricksConfig(
        host="https://adb-1.example.com",
        token="t",
        warehouse_id="w1",
        env="dev",
        catalog="autoresolve_dev",
    )
    params = build_warehouse_connection_params(cfg)
    assert params.server_hostname == "adb-1.example.com"
    assert params.http_path == "/sql/1.0/warehouses/w1"
