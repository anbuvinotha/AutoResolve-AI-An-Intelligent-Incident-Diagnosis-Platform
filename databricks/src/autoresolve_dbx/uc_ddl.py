"""Generate Unity Catalog DDL for a target environment."""

from __future__ import annotations

from autoresolve_dbx.naming import MEDALLION_SCHEMAS, catalog_name, normalize_env


def render_catalog_and_schemas_sql(env: str) -> str:
    """Render CREATE CATALOG / SCHEMA statements for ``env``."""

    env_norm = normalize_env(env)
    cat = catalog_name(env_norm)
    lines = [
        f"-- AutoResolve AI UC bootstrap for env={env_norm}",
        f"CREATE CATALOG IF NOT EXISTS {cat}",
        f"COMMENT 'AutoResolve AI Lakehouse catalog ({env_norm})';",
        "",
    ]
    comments = {
        "bronze": "Bronze: raw append-only telemetry landing tables",
        "silver": "Silver: cleaned, validated, normalized, correlated signals",
        "gold": "Gold: incident summaries, RCA, knowledge, feedback marts",
        "ai": "AI: embedding corpora, watermarks, vector sync sources",
        "ops": "Ops: pipeline control, quarantine views, run metadata",
    }
    for schema in MEDALLION_SCHEMAS:
        lines.append(f"CREATE SCHEMA IF NOT EXISTS {cat}.{schema}")
        lines.append(f"COMMENT '{comments[schema]}';")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_volumes_sql(env: str) -> str:
    """Render CREATE VOLUME statements for landing/quarantine/artifacts."""

    env_norm = normalize_env(env)
    cat = catalog_name(env_norm)
    return (
        f"-- AutoResolve AI volumes for env={env_norm}\n"
        f"CREATE VOLUME IF NOT EXISTS {cat}.bronze.landing\n"
        "COMMENT 'Landing zone for logs/metrics/alerts/deployment event files (Auto Loader)';\n\n"
        f"CREATE VOLUME IF NOT EXISTS {cat}.bronze.quarantine\n"
        "COMMENT 'Quarantine for unreadable or rejected ingest files';\n\n"
        f"CREATE VOLUME IF NOT EXISTS {cat}.ops.artifacts\n"
        "COMMENT 'Operational artifacts for pipeline jobs';\n"
    )


LANDING_SUBDIRS: tuple[str, ...] = ("logs", "metrics", "alerts", "deployments")
