"""Pipeline monitoring SQL helpers (Phase 17) — freshness / quarantine probes."""

from __future__ import annotations

from autoresolve_dbx.naming import fq_table


def gold_freshness_sql(env: str = "dev", *, lag_minutes: int = 15) -> str:
    """Return SQL that flags Gold incident_summary lag vs SLO window."""

    table = fq_table(env, "gold", "incident_summary")
    return f"""
SELECT
  COUNT(*) AS row_count,
  MAX(_processed_at) AS last_processed_at,
  CASE
    WHEN MAX(_processed_at) IS NULL THEN TRUE
    WHEN MAX(_processed_at) < current_timestamp() - INTERVAL {int(lag_minutes)} MINUTES
      THEN TRUE
    ELSE FALSE
  END AS stale
FROM {table}
""".strip()


def bronze_quarantine_count_sql(env: str = "dev") -> str:
    """Count recent Bronze quarantine file rows (ops control table)."""

    table = fq_table(env, "ops", "bronze_quarantine_files")
    return f"""
SELECT COUNT(*) AS quarantine_files
FROM {table}
WHERE recorded_at >= current_timestamp() - INTERVAL 24 HOURS
""".strip()


def embedding_watermark_sql(env: str = "dev") -> str:
    table = fq_table(env, "ai", "embedding_job_watermark")
    return f"""
SELECT job_name, embedding_version, status, documents_written, last_source_updated_at, last_success_at
FROM {table}
ORDER BY last_success_at DESC
LIMIT 20
""".strip()


def vector_search_watermark_sql(env: str = "dev") -> str:
    table = fq_table(env, "ai", "vector_search_sync_watermark")
    return f"""
SELECT index_name, embedding_version, status, documents_synced, last_sync_at
FROM {table}
ORDER BY last_sync_at DESC
LIMIT 20
""".strip()


def recommended_job_notifications() -> dict[str, object]:
    """Template for Databricks Workflow email_notifications (fill recipients)."""

    return {
        "on_start": [],
        "on_success": [],
        "on_failure": ["{{PIPELINE_ONCALL_EMAIL}}"],
        "no_alert_for_skipped_runs": True,
    }
