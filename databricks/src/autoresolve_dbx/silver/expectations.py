"""DLT expectation declarations for Silver (catalog only; DLT runtime optional)."""

from __future__ import annotations

from autoresolve_dbx.silver.validate import expectation_catalog


def dlt_expectation_map() -> dict[str, str]:
    """Map expectation name → SQL constraint for ``@dlt.expect_or_drop`` style wiring."""

    return {item["name"]: item["constraint"] for item in expectation_catalog()}
