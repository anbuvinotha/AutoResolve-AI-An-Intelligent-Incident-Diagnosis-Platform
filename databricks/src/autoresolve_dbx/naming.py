"""Shared naming helpers for Unity Catalog objects."""

from __future__ import annotations

from typing import Final

MEDALLION_SCHEMAS: Final[tuple[str, ...]] = ("bronze", "silver", "gold", "ai", "ops")
ALLOWED_ENVS: Final[frozenset[str]] = frozenset({"local", "dev", "staging", "prod"})


def normalize_env(env: str) -> str:
    """Normalize and validate environment name."""

    normalized = env.strip().lower()
    if not normalized:
        raise ValueError("env must be a non-empty string")
    if normalized not in ALLOWED_ENVS:
        raise ValueError(f"unsupported env '{normalized}'; allowed={sorted(ALLOWED_ENVS)}")
    return normalized


def catalog_name(env: str) -> str:
    """Return catalog name for an environment (local|dev|staging|prod)."""

    return f"autoresolve_{normalize_env(env)}"


def fq_schema(env: str, schema: str) -> str:
    """Build fully-qualified schema name."""

    schema_norm = schema.strip().lower()
    if schema_norm not in MEDALLION_SCHEMAS:
        raise ValueError(f"unsupported schema '{schema}'; allowed={list(MEDALLION_SCHEMAS)}")
    return f"{catalog_name(env)}.{schema_norm}"


def fq_table(env: str, schema: str, table: str) -> str:
    """Build fully-qualified Unity Catalog table name."""

    table_norm = table.strip()
    if not table_norm:
        raise ValueError("table is required")
    return f"{fq_schema(env, schema)}.{table_norm}"


def fq_volume(env: str, schema: str, volume: str) -> str:
    """Build fully-qualified Unity Catalog volume name."""

    volume_norm = volume.strip()
    if not volume_norm:
        raise ValueError("volume is required")
    return f"{fq_schema(env, schema)}.{volume_norm}"


def volume_path(env: str, schema: str, volume: str, *parts: str) -> str:
    """Build a /Volumes/... path under a UC volume."""

    base = f"/Volumes/{catalog_name(env)}/{schema.strip().lower()}/{volume.strip()}"
    cleaned = [p.strip("/\\") for p in parts if p and p.strip("/\\")]
    if not cleaned:
        return base
    return base + "/" + "/".join(cleaned)
