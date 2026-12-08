# Environment Matrix & Secrets Checklist

**Phase:** 22

## Environments

| Env | Typical host | Catalog | Compose? |
|---|---|---|---|
| `local` | Developer laptop | `autoresolve_dev` or none | Yes (default) |
| `dev` | Shared sandbox | `autoresolve_dev` | Optional |
| `staging` | Pre-prod | `autoresolve_staging` | No — managed Postgres + registry images |
| `prod` | Production | `autoresolve_prod` | No |

## Backend toggles by environment

| Setting | local | dev | staging | prod |
|---|---|---|---|---|
| `APP_ENV` | `local` | `dev` | `staging` | `prod` |
| `APP_DEBUG` | `true` | `true` | `false` | `false` |
| `PERSISTENCE_BACKEND` | `sql` (Compose) / `memory` (venv) | `sql` | `sql` | `sql` |
| `INCIDENT_BACKEND` | `memory` | `memory`→`warehouse` | `warehouse` | `warehouse` |
| `VECTOR_BACKEND` | `memory` | `memory`→VS | VS | VS |
| `LLM_BACKEND` | `heuristic` | `heuristic`→`serving` | `serving` | `serving` |
| `MLFLOW_BACKEND` | `memory` | `memory`/`mlflow` | `mlflow` | `mlflow` |
| `HEALTH_CHECK_DATABRICKS` | `false` | `false` | `true` when warehouse required | `true` |
| `METRICS_ENABLED` | `true` | `true` | `true` | `true` |
| `RUN_MIGRATIONS` | `true` | job or entrypoint | controlled job preferred | controlled job preferred |

## Secrets & config checklist

Never commit values — set in `.env`, secret manager, or GitHub Environments.

### Always required (API)

- [ ] `JWT_SECRET_KEY` (unique per env; not Compose default)  
- [ ] `DATABASE_URL` (when `PERSISTENCE_BACKEND=sql`)  
- [ ] `CORS_ORIGINS` (exact UI origins)  

### Databricks / AI (when leaving offline defaults)

- [ ] `DATABRICKS_HOST`  
- [ ] `DATABRICKS_TOKEN` (or OAuth federation)  
- [ ] `DATABRICKS_WAREHOUSE_ID` / `DATABRICKS_HTTP_PATH`  
- [ ] `DATABRICKS_CATALOG` / `DATABRICKS_ENV`  
- [ ] `LLM_ENDPOINT_URL` (+ model version)  
- [ ] `VECTOR_SEARCH_ENDPOINT` / `VECTOR_SEARCH_INDEX`  
- [ ] `EMBEDDING_*` as applicable  
- [ ] `MLFLOW_TRACKING_URI` when `MLFLOW_BACKEND=mlflow`  

### CD (GitHub)

- [ ] Repository variable `ENABLE_CD=true` only when ready  
- [ ] `REGISTRY_URL`  
- [ ] `REGISTRY_USERNAME`  
- [ ] `REGISTRY_PASSWORD`  
- [ ] `DEPLOY_WEBHOOK_URL` (optional but recommended)  
- [ ] Environment protection rules for `prod` (required reviewers)  

### Seed / ops

- [ ] Rotate seed user passwords or disable seed in prod  
- [ ] Pipeline on-call email in job notifications (`{{PIPELINE_ONCALL_EMAIL}}`)  

## Smoke users (non-prod)

Documented in auth phase: `admin@` / `engineer@` / `viewer@autoresolve.example.com` — **local/dev only**.
