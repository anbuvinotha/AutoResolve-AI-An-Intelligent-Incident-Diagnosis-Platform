# Service Principals & Identity

**Phase:** 4

## Principals

| Principal | Purpose | UC privileges (summary) |
|---|---|---|
| Pipeline SP | Workflows / DLT / embedding jobs | USE + CREATE/MODIFY on bronze/silver/gold/ai/ops; READ/WRITE landing & quarantine volumes |
| API SP | FastAPI SQL Warehouse reads | USE catalog; SELECT on gold (+ ai as needed) |
| Engineers group | Interactive analysis | SELECT on silver/gold/ops; READ quarantine; **no** prod bronze write |
| Admins group | Platform ownership | ALL PRIVILEGES on catalog (or metastore-scoped admin) |

SQL template: `databricks/sql/uc/003_grants_service_principals.sql`

## Rules

1. **No personal PATs** in production jobs — use service principals (OAuth / SP credentials).
2. Separate Pipeline SP and API SP (blast radius).
3. Prefer secret scopes / cloud secret manager over notebook-embedded tokens.
4. Rotate credentials on a defined schedule; revoke on offboarding.
5. Job clusters should run as the Pipeline SP (run-as identity).

## Mapping to application config

FastAPI uses API SP credentials via:

- `DATABRICKS_HOST`
- `DATABRICKS_TOKEN` (or federated auth in future)
- `DATABRICKS_WAREHOUSE_ID`
- `DATABRICKS_CATALOG`

See `.env.example` and `autoresolve_dbx.config.DatabricksConfig`.
