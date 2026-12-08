"""Medallion data-contract presence checks (docs ↔ package constants)."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DBX_SRC = ROOT / "databricks" / "src"
if str(DBX_SRC) not in sys.path:
    sys.path.insert(0, str(DBX_SRC))

from autoresolve_dbx.bronze.contracts import BRONZE_COLUMNS, BRONZE_SOURCES
from autoresolve_dbx.silver.contracts import silver_tables


def _markdown_table_names(path: Path) -> set[str]:
    text = path.read_text(encoding="utf-8")
    # Capture backtick-wrapped table-like tokens in tables (raw_logs, incident_summary, …)
    return set(re.findall(r"`([a-z][a-z0-9_]*)`", text))


def test_bronze_docs_mention_source_tables() -> None:
    docs = ROOT / "docs" / "data-contracts" / "bronze.md"
    names = _markdown_table_names(docs)
    for source in BRONZE_SOURCES.values():
        assert source.table in names, f"{source.table} missing from bronze.md"


def test_bronze_columns_documented() -> None:
    docs = (ROOT / "docs" / "data-contracts" / "bronze.md").read_text(encoding="utf-8")
    for col in BRONZE_COLUMNS:
        assert col in docs, f"bronze column {col} missing from bronze.md"


def test_silver_tables_documented() -> None:
    docs = ROOT / "docs" / "data-contracts" / "silver.md"
    names = _markdown_table_names(docs)
    for table in silver_tables():
        assert table in names, f"{table} missing from silver.md"


def test_gold_core_tables_documented() -> None:
    docs = ROOT / "docs" / "data-contracts" / "gold.md"
    names = _markdown_table_names(docs)
    for table in (
        "incident_summary",
        "historical_rca",
        "knowledge_base",
        "engineer_feedback",
    ):
        assert table in names, f"{table} missing from gold.md"
