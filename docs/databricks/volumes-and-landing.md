# Volumes & Landing Zones

**Phase:** 4

## Preferred: Managed UC Volumes

| Volume | Path pattern | Purpose |
|---|---|---|
| `bronze.landing` | `/Volumes/{catalog}/bronze/landing/{source}/` | Auto Loader inputs |
| `bronze.quarantine` | `/Volumes/{catalog}/bronze/quarantine/` | Bad files |
| `ops.artifacts` | `/Volumes/{catalog}/ops/artifacts/` | Job artifacts |

Sources: `logs`, `metrics`, `alerts`, `deployments` (`autoresolve_dbx.landing`).

DDL: `databricks/sql/uc/002_volumes.sql`

## Optional: External locations

Use when organizational policy requires data to live in a specific cloud storage account.

1. Create a **storage credential** (cloud IAM role / SP).
2. `CREATE EXTERNAL LOCATION` (see `004_external_location_template.sql`).
3. Either:
   - Create an **external volume** on a subpath, or
   - Point Auto Loader at the external URL directly (document the URI in env config).

Do not commit cloud account names or secrets; keep them in workspace secrets / IaC variable stores.

## Directory bootstrap

After volume creation, create source prefixes (UI, `dbutils.fs.mkdirs`, or job init):

```
/Volumes/autoresolve_dev/bronze/landing/logs/
/Volumes/autoresolve_dev/bronze/landing/metrics/
/Volumes/autoresolve_dev/bronze/landing/alerts/
/Volumes/autoresolve_dev/bronze/landing/deployments/
```

Python path helpers:

```python
from autoresolve_dbx.landing import all_landing_paths, quarantine_path
all_landing_paths("dev")
quarantine_path("dev", "unreadable")
```

## Security notes

- Pipeline SP: READ+WRITE on landing and quarantine.
- Engineers: READ quarantine for triage; no write to prod landing unless explicitly approved.
- Landing should accept only known exporters / approved write identities upstream of Databricks.
