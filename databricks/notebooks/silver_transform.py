# Databricks notebook source
# MAGIC %md
# MAGIC # Silver transform
# MAGIC Thin entrypoint — logic in `autoresolve_dbx.silver`.
# MAGIC
# MAGIC Widgets: `env`, `correlation_window_minutes`

# COMMAND ----------

dbutils.widgets.text("env", "dev")
dbutils.widgets.text("correlation_window_minutes", "15")
dbutils.widgets.text("catalog", "autoresolve_dev")

env = dbutils.widgets.get("env")
window_minutes = int(dbutils.widgets.get("correlation_window_minutes"))

# COMMAND ----------

import sys
from pathlib import Path

for candidate in (
    Path.cwd() / "src",
    Path("/Workspace/Repos/autoresolve/databricks/src"),
):
    if candidate.exists() and str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from autoresolve_dbx.silver.contracts import SilverTransformConfig
from autoresolve_dbx.silver.transform import run_silver_transform_spark
from autoresolve_dbx.naming import catalog_name

assert catalog_name(env)

# COMMAND ----------

config = SilverTransformConfig(env=env, correlation_window_minutes=window_minutes)
result = run_silver_transform_spark(spark, config)
print(
    f"batch_id={result.batch_id} accepted={result.accepted} "
    f"quarantined={result.quarantined} correlated={result.correlated_rows}"
)
