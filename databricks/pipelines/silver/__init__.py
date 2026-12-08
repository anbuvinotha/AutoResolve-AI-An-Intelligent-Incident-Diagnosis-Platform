"""Silver pipeline entry wrappers used by notebooks/jobs."""

from __future__ import annotations

from typing import Any

from autoresolve_dbx.silver.contracts import SilverTransformConfig
from autoresolve_dbx.silver.transform import SilverBatchResult, run_silver_transform_spark


def run(
    spark: Any,
    env: str,
    *,
    correlation_window_minutes: int = 15,
    batch_id: str | None = None,
) -> SilverBatchResult:
    """Notebook-friendly Silver transform entrypoint."""

    config = SilverTransformConfig(
        env=env,
        correlation_window_minutes=correlation_window_minutes,
    )
    return run_silver_transform_spark(spark, config, batch_id=batch_id)
