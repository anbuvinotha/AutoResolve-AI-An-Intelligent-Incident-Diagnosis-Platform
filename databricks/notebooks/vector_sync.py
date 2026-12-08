# Databricks notebook source
# MAGIC %md
# MAGIC # Vector Search sync
# MAGIC Thin entrypoint — logic in `autoresolve_dbx.vector_search`.
# MAGIC
# MAGIC Widgets: `env`, `embedding_version`, `dry_run`, `trigger_sync`

# COMMAND ----------

dbutils.widgets.text("env", "dev")
dbutils.widgets.text("embedding_version", "v1")
dbutils.widgets.text("embedding_dim", "1024")
dbutils.widgets.text("dry_run", "true")
dbutils.widgets.text("trigger_sync", "false")
dbutils.widgets.text("catalog", "autoresolve_dev")

env = dbutils.widgets.get("env")
embedding_version = dbutils.widgets.get("embedding_version")
embedding_dim = int(dbutils.widgets.get("embedding_dim"))
dry_run = dbutils.widgets.get("dry_run").strip().lower() in {"1", "true", "yes"}
trigger_sync = dbutils.widgets.get("trigger_sync").strip().lower() in {"1", "true", "yes"}

# COMMAND ----------

import sys
from pathlib import Path

for candidate in (
    Path.cwd() / "src",
    Path("/Workspace/Repos/autoresolve/databricks/src"),
):
    if candidate.exists() and str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from autoresolve_dbx.vector_search.contracts import VectorSearchSyncConfig
from autoresolve_dbx.vector_search.sync import run_vector_search_sync_spark
from autoresolve_dbx.naming import catalog_name

assert catalog_name(env)

# COMMAND ----------

config = VectorSearchSyncConfig(
    env=env,
    embedding_version=embedding_version,
    embedding_dimension=embedding_dim,
    dry_run=dry_run,
    trigger_sync=trigger_sync and not dry_run,
)
result = run_vector_search_sync_spark(spark, config)
print(
    f"batch_id={result.batch_id} index={result.index_name} "
    f"status={result.status} docs={result.documents_synced} detail={result.detail}"
)
print(result.plan.as_dict())
