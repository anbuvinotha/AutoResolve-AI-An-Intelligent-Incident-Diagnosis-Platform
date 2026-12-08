# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze ingest
# MAGIC Thin entrypoint — logic lives in `autoresolve_dbx.bronze`.
# MAGIC
# MAGIC Widgets: `env`, `domain` (`all`|logs|metrics|alerts|deployments), `format` (`text`|json)

# COMMAND ----------

dbutils.widgets.text("env", "dev")
dbutils.widgets.text("domain", "all")
dbutils.widgets.text("format", "text")
dbutils.widgets.text("catalog", "autoresolve_dev")

env = dbutils.widgets.get("env")
domain = dbutils.widgets.get("domain")
cloud_format = dbutils.widgets.get("format")

# COMMAND ----------

import sys
from pathlib import Path

# Repo-style install: add workspace files path or wheel. Local/dev fallback:
for candidate in (
    Path.cwd() / "src",
    Path("/Workspace/Repos/autoresolve/databricks/src"),
):
    if candidate.exists() and str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from autoresolve_dbx.bronze.ingest import ingest_all_sources, ingest_source
from autoresolve_dbx.naming import catalog_name

assert catalog_name(env)  # validate env early

# COMMAND ----------

if domain.strip().lower() == "all":
    plans = ingest_all_sources(spark, env, cloud_files_format=cloud_format)
    print(f"completed_domains={[p.domain for p in plans]} batch_id={plans[0].batch_id}")
else:
    plan = ingest_source(spark, env, domain, cloud_files_format=cloud_format)
    print(f"completed_domain={plan.domain} table={plan.table_fqn} batch_id={plan.batch_id}")
