"""Gold layer — incident summary and historical RCA serving marts."""

from autoresolve_dbx.gold.contracts import GoldPublishConfig, gold_tables
from autoresolve_dbx.gold.publish import GoldPublishResult, publish_from_silver_frames, run_gold_publish_spark

__all__ = [
    "GoldPublishConfig",
    "GoldPublishResult",
    "gold_tables",
    "publish_from_silver_frames",
    "run_gold_publish_spark",
]
