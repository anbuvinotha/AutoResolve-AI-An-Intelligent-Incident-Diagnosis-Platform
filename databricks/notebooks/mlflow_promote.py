# Databricks notebook source
# MLflow Model Registry promotion checklist (Phase 18)
#
# This notebook documents the workspace-side steps that complement
# POST /api/v1/admin/mlflow/models/register|promote when using a Databricks
# tracking URI / Unity Catalog Model Registry.
#
# Widgets (optional):
#   model_name, version, stage (Staging|Production|Archived)

from __future__ import annotations

MODEL_NAME = "autoresolve-diagnosis"
VERSION = "1"
STAGE = "Staging"

try:
    MODEL_NAME = dbutils.widgets.get("model_name")  # type: ignore[name-defined]
    VERSION = dbutils.widgets.get("version")  # type: ignore[name-defined]
    STAGE = dbutils.widgets.get("stage")  # type: ignore[name-defined]
except Exception:
    pass

print(
    f"""
Promotion checklist for {MODEL_NAME} v{VERSION} → {STAGE}
1. Confirm eval / feedback quality for the candidate prompt+model.
2. Prefer API promote in app envs using memory/registry adapters:
     POST /api/v1/admin/mlflow/models/promote
3. In Databricks workspace with UC Model Registry, transition stage via UI or:
     from mlflow.tracking import MlflowClient
     MlflowClient().transition_model_version_stage(
         name="{MODEL_NAME}", version="{VERSION}", stage="{STAGE}",
         archive_existing_versions=True,
     )
4. Update Model Serving endpoint / LLM_ENDPOINT_URL / DIAGNOSIS_PROMPT_VERSION.
5. Watch Phase 17 metrics: diagnosis latency, failure rate, RAG hit rate.
"""
)
