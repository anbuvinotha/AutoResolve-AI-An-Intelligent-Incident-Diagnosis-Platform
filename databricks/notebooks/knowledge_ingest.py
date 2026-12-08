# Databricks notebook source
# MAGIC %md
# MAGIC # Knowledge base ingest
# MAGIC Thin entrypoint — logic in `autoresolve_dbx.knowledge`.
# MAGIC
# MAGIC Widgets: `env`, `docs_dir`, `min_rca_confidence`

# COMMAND ----------

dbutils.widgets.text("env", "dev")
dbutils.widgets.text("docs_dir", "/Volumes/autoresolve_dev/ops/artifacts/knowledge_docs")
dbutils.widgets.text("min_rca_confidence", "0.55")
dbutils.widgets.text("catalog", "autoresolve_dev")

env = dbutils.widgets.get("env")
docs_dir = dbutils.widgets.get("docs_dir").strip() or None
min_rca_confidence = float(dbutils.widgets.get("min_rca_confidence"))

# COMMAND ----------

import sys
from pathlib import Path

for candidate in (
    Path.cwd() / "src",
    Path("/Workspace/Repos/autoresolve/databricks/src"),
):
    if candidate.exists() and str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from autoresolve_dbx.knowledge.contracts import KnowledgeIngestConfig
from autoresolve_dbx.knowledge.ingest import run_knowledge_ingest_spark
from autoresolve_dbx.naming import catalog_name

assert catalog_name(env)

# COMMAND ----------

config = KnowledgeIngestConfig(env=env, min_rca_confidence=min_rca_confidence)
result = run_knowledge_ingest_spark(spark, config, docs_dir=docs_dir)
print(
    f"batch_id={result.batch_id} articles={result.articles} "
    f"approved={result.approved} candidates={result.candidates} by_type={result.by_source_type}"
)
