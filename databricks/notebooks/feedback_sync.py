# Databricks notebook source
# Feedback sync — Postgres/API SoR → gold.engineer_feedback
#
# Operator steps:
# 1. Ensure gold.engineer_feedback DDL exists (Phase 7).
# 2. As admin, GET /api/v1/feedback/unsynced (or load a JSON export).
# 3. Run this notebook to MERGE into Gold.
# 4. POST /api/v1/feedback/mark-synced with feedback_ids.
#
# Knowledge ingest (Phase 8) reads gold.engineer_feedback and creates
# unapproved candidates only when rating in {agree, partial} AND corrected_root_cause set.

from __future__ import annotations

import json
from datetime import UTC, datetime

from pyspark.sql import SparkSession

from autoresolve_dbx.feedback.sync import to_gold_feedback_rows
from autoresolve_dbx.naming import fq_table

# Widgets (Databricks)
# dbutils.widgets.text("env", "dev")
# dbutils.widgets.text("feedback_json", "[]")

spark = SparkSession.builder.getOrCreate()
env = "dev"
try:
    env = dbutils.widgets.get("env")  # type: ignore[name-defined]
except Exception:
    pass

raw_json = "[]"
try:
    raw_json = dbutils.widgets.get("feedback_json")  # type: ignore[name-defined]
except Exception:
    pass

payload = json.loads(raw_json or "[]")
if not isinstance(payload, list):
    raise ValueError("feedback_json must be a JSON array")

gold_rows = to_gold_feedback_rows(payload)
target = fq_table(env, "gold", "engineer_feedback")
if not gold_rows:
    print("no feedback rows to sync")
else:
    df = spark.createDataFrame(gold_rows)
    df.createOrReplaceTempView("feedback_batch")
    spark.sql(
        f"""
        MERGE INTO {target} AS t
        USING feedback_batch AS s
        ON t.feedback_id = s.feedback_id
        WHEN MATCHED THEN UPDATE SET *
        WHEN NOT MATCHED THEN INSERT *
        """
    )
    print(f"synced {len(gold_rows)} feedback rows into {target} at {datetime.now(tz=UTC).isoformat()}")
