"""Gold pipeline entry wrappers used by notebooks/jobs."""

from __future__ import annotations

from typing import Any

from autoresolve_dbx.gold.contracts import GoldPublishConfig
from autoresolve_dbx.gold.publish import GoldPublishResult, run_gold_publish_spark


def run(spark: Any, env: str, *, draft_rca_enabled: bool = True) -> GoldPublishResult:
    """Notebook-friendly Gold publish entrypoint."""

    config = GoldPublishConfig(env=env, draft_rca_enabled=draft_rca_enabled)
    return run_gold_publish_spark(spark, config)
