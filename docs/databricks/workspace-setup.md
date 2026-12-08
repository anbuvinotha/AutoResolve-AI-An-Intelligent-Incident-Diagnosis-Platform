# Databricks Workspace Setup

**Phase:** 4  
**Status:** Offline-complete runbook (apply in workspace when credentials available)

## Prerequisites

1. Databricks workspace with **Unity Catalog** metastore attached
2. Permission to create catalogs (metastore admin or delegated)
3. Service principals for pipeline + API (see [service-principals.md](service-principals.md))
4. SQL Warehouse for API/serving reads (see [sql-warehouse.md](sql-warehouse.md))
5. Storage plan for landing: managed Volumes (preferred) or external location ([volumes-and-landing.md](volumes-and-landing.md))

## Bootstrap sequence

1. Create / identify service principals and groups.
2. Render env-specific DDL if not using `dev` defaults:

```bash
python databricks/scripts/render_uc_ddl.py --env staging --out-dir /tmp/autoresolve-ddl
```

3. Execute in order (SQL editor or `databricks bundle` / API):
   - `databricks/sql/uc/001_catalog_and_schemas.sql` (or rendered file)
   - `databricks/sql/uc/002_volumes.sql`
   - Optionally `004_external_location_template.sql` if required by policy
   - `003_grants_service_principals.sql` after replacing placeholders
4. Create landing subfolders under the volume (logs/metrics/alerts/deployments).
5. Create SQL Warehouse; note `WAREHOUSE_ID` / HTTP path.
6. Import Workflow JSON from `databricks/jobs/` (**paused** schedules by default).
7. Store secrets in a Databricks secret scope (never in git):
   - Pipeline SP token / OAuth federation
   - API host credentials for FastAPI runtime

## Environment matrix

| Env | Catalog | Notes |
|---|---|---|
| local | `autoresolve_local` | Optional; often share `dev` |
| dev | `autoresolve_dev` | Default SQL in repo |
| staging | `autoresolve_staging` | Render DDL |
| prod | `autoresolve_prod` | Stricter grants; no engineer bronze write |

## Verification checklist

- [ ] `SHOW SCHEMAS IN autoresolve_{env}` lists bronze/silver/gold/ai/ops
- [ ] `LIST '/Volumes/autoresolve_{env}/bronze/landing'` succeeds for pipeline SP
- [ ] Warehouse can `SELECT 1` and `USE CATALOG autoresolve_{env}`
- [ ] Workflow definitions exist and are **PAUSED** until Phase 5+ notebooks exist
- [ ] FastAPI `.env` has `DATABRICKS_HOST`, `DATABRICKS_TOKEN`, `DATABRICKS_WAREHOUSE_ID`, `DATABRICKS_CATALOG`

## Out of scope for Phase 4

Bronze Auto Loader implementations, Silver/Gold transforms, Vector Search indexes, Model Serving endpoints — later phases.
