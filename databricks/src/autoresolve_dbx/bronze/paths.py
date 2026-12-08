"""Checkpoint and schema-location paths for Bronze Auto Loader."""

from __future__ import annotations

from autoresolve_dbx.bronze.contracts import get_bronze_source
from autoresolve_dbx.naming import volume_path


def checkpoint_path(env: str, domain: str) -> str:
    """Auto Loader / streaming checkpoint location under ops.artifacts."""

    source = get_bronze_source(domain)
    return volume_path(env, "ops", "artifacts", "checkpoints", "bronze", source.domain)


def schema_location_path(env: str, domain: str) -> str:
    """Auto Loader schema evolution location."""

    source = get_bronze_source(domain)
    return volume_path(env, "ops", "artifacts", "schemas", "bronze", source.domain)


def bad_records_path(env: str, domain: str, batch_id: str) -> str:
    """Path for Auto Loader badRecordsPath under quarantine volume."""

    source = get_bronze_source(domain)
    return volume_path(env, "bronze", "quarantine", source.domain, batch_id)
