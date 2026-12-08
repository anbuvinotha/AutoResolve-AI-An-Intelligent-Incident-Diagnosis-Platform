# SQL Warehouse Connection Patterns

**Phase:** 4

## Role

The SQL Warehouse is the **API read path** to Gold (and optionally `ai`) for incident browse and diagnosis context assembly. Interactive BI may share the warehouse with appropriate queues.

## Configuration

| Variable | Example | Notes |
|---|---|---|
| `DATABRICKS_HOST` | `https://adb-xxxx.azuredatabricks.net` | Workspace URL |
| `DATABRICKS_TOKEN` | *** | API SP token / secret |
| `DATABRICKS_WAREHOUSE_ID` | `abc123def` | Warehouse id |
| `DATABRICKS_HTTP_PATH` | `/sql/1.0/warehouses/abc123def` | Optional override |
| `DATABRICKS_CATALOG` | `autoresolve_dev` | Default catalog |

## Connection assembly (no I/O)

Python helper (importable):

```python
from autoresolve_dbx.config import DatabricksConfig
from autoresolve_dbx.warehouse import build_warehouse_connection_params

cfg = DatabricksConfig(
    host="https://adb-xxxx.azuredatabricks.net",
    token="***",
    warehouse_id="abc123",
    env="dev",
    catalog="autoresolve_dev",
)
params = build_warehouse_connection_params(cfg)
# params.as_kwargs() -> databricks.sql.connect(**kwargs)
```

Runtime connect:

```python
from autoresolve_dbx.warehouse import connect_warehouse
conn = connect_warehouse(cfg)
```

Requires `databricks-sql-connector` on the API host or job environment.

## Query conventions

1. Always set / use fully-qualified names: `autoresolve_{env}.gold.incident_summary`.
2. Parameterize predicates; never string-concatenate user input into SQL.
3. Enforce statement timeouts aligned with SLA budgets (`docs/engineering/sla-slo.md`).
4. Prefer Serverless or appropriately sized warehouse; isolate from heavy ETL clusters.

## Health check

Readiness (Phase 13+) should run a cheap probe, e.g. `SELECT 1`, optionally `SHOW SCHEMAS IN {catalog}` with short timeout.
