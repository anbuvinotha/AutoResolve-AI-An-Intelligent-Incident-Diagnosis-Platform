# MLflow (Phase 18)

**Status:** COMPLETE

## Purpose

Track diagnosis prompt/model/retriever versions in MLflow (or an offline in-memory adapter), persist `mlflow_run_id` on diagnoses, and provide an admin registration → stage promotion workflow (FR-A5).

## Tracking

| Setting | Values | Behavior |
|---|---|---|
| `MLFLOW_BACKEND` | `auto` \| `memory` \| `mlflow` \| `off` | `auto`: memory in local/test; real client when URI set |
| `MLFLOW_TRACKING_URI` | URI | Required for `mlflow` backend |
| `MLFLOW_EXPERIMENT_NAME` | string | Default `autoresolve-diagnosis` |
| `MLFLOW_REGISTERED_MODEL` | string | Default `autoresolve-diagnosis` |
| `DIAGNOSIS_PROMPT_VERSION` | string | Tagged on every diagnosis run |

Install real client: `pip install 'autoresolve-api[mlflow]'`.

### Per-diagnosis run

`DiagnosisService` starts a run with tags (`incident_id`, `diagnosis_id`, `prompt_version`, …), logs params (`model_version`, `retriever_version`, `status`, …) and metrics (`confidence`, `evidence_count`), then ends `FINISHED` / `FAILED`.

**Degradation:** MLflow failures never fail diagnosis; `mlflow_run_id` may be null (architecture §18).

## Registration & promotion

Admin API (JWT admin):

| Method | Path |
|---|---|
| GET | `/api/v1/admin/mlflow/models` |
| POST | `/api/v1/admin/mlflow/models/register` |
| POST | `/api/v1/admin/mlflow/models/promote` |

Stages: `None` → `Staging` → `Production` (or `Archived`). Promoting to Staging/Production archives the previous version in that stage by default.

### Recommended workflow

```
1. Ship prompt/model change behind DIAGNOSIS_PROMPT_VERSION / LLM_MODEL_VERSION
2. Run diagnoses in Staging; review confidence + feedback
3. Admin POST .../register { version_label, source_run_id? }
4. Admin POST .../promote { version, stage: "Staging" }
5. After eval, promote to "Production"
6. Point Model Serving / LLM_ENDPOINT at the promoted artifact (ops step)
```

Databricks notebook helper: `databricks/notebooks/mlflow_promote.py` (documents UC/Model Registry steps).

## Artifacts

| Area | Path |
|---|---|
| Port | `domain/ports.MlflowPort` |
| Memory adapter | `infrastructure/mlflow_tracking/memory.py` |
| Real adapter | `infrastructure/mlflow_tracking/client.py` |
| Registry service | `application/services/mlflow_registry.py` |
| Admin routes | `api/routes/mlflow_admin.py` |

## Next

Phase 19 — Docker. **COMPLETE** — see `docker-phase19.md`. Next: Phase 20 CI/CD.
