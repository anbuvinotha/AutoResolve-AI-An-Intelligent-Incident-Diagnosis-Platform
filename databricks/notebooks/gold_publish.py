# Databricks notebook source
# MAGIC %md
# MAGIC # Gold publish
# MAGIC Thin entrypoint — logic in `autoresolve_dbx.gold`.
# MAGIC
# MAGIC Widgets: `env`, `draft_rca_enabled`

# COMMAND ----------

dbutils.widgets.text("env", "dev")
dbutils.widgets.text("draft_rca_enabled", "true")
dbutils.widgets.text("catalog", "autoresolve_dev")

env = dbutils.widgets.get("env")
draft_rca_enabled = dbutils.widgets.get("draft_rca_enabled").strip().lower() in {
    "1",
    "true",
    "yes",
    "y",
}

# COMMAND ----------

import sys
from pathlib import Path

for candidate in (
    Path.cwd() / "src",
    Path("/Workspace/Repos/autoresolve/databricks/src"),
):
    if candidate.exists() and str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from autoresolve_dbx.gold.contracts import GoldPublishConfig
from autoresolve_dbx.gold.publish import run_gold_publish_spark
from autoresolve_dbx.naming import catalog_name

assert catalog_name(env)

# COMMAND ----------

config = GoldPublishConfig(env=env, draft_rca_enabled=draft_rca_enabled)
result = run_gold_publish_spark(spark, config)
print(f"batch_id={result.batch_id} incidents={result.incidents} rcas={result.rcas}")
