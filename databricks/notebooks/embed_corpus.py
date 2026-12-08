# Databricks notebook source
# MAGIC %md
# MAGIC # Embed Gold corpus
# MAGIC Thin entrypoint — logic in `autoresolve_dbx.embeddings`.
# MAGIC
# MAGIC Widgets: `env`, `embedding_model`, `embedding_version`, `embedding_dim`, `force_full_reembed`, `prefer_http_embedder`

# COMMAND ----------

dbutils.widgets.text("env", "dev")
dbutils.widgets.text("embedding_model", "databricks-gte-large-en")
dbutils.widgets.text("embedding_version", "v1")
dbutils.widgets.text("embedding_dim", "1024")
dbutils.widgets.text("force_full_reembed", "false")
dbutils.widgets.text("prefer_http_embedder", "false")
dbutils.widgets.text("catalog", "autoresolve_dev")

env = dbutils.widgets.get("env")
embedding_model = dbutils.widgets.get("embedding_model")
embedding_version = dbutils.widgets.get("embedding_version")
embedding_dim = int(dbutils.widgets.get("embedding_dim"))
force_full = dbutils.widgets.get("force_full_reembed").strip().lower() in {"1", "true", "yes"}
prefer_http = dbutils.widgets.get("prefer_http_embedder").strip().lower() in {"1", "true", "yes"}

# COMMAND ----------

import sys
from pathlib import Path

for candidate in (
    Path.cwd() / "src",
    Path("/Workspace/Repos/autoresolve/databricks/src"),
):
    if candidate.exists() and str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from autoresolve_dbx.embeddings.contracts import EmbeddingJobConfig
from autoresolve_dbx.embeddings.job import run_embedding_job_spark
from autoresolve_dbx.naming import catalog_name

assert catalog_name(env)

# COMMAND ----------

config = EmbeddingJobConfig(
    env=env,
    embedding_model=embedding_model,
    embedding_version=embedding_version,
    embedding_dim=embedding_dim,
    force_full_reembed=force_full,
)
result = run_embedding_job_spark(spark, config, prefer_http_embedder=prefer_http)
print(
    f"batch_id={result.batch_id} chunks={result.chunks_written} "
    f"docs={result.documents_written} model={result.embedding_model} version={result.embedding_version}"
)
