# Silver Layer (Phase 6)

**Status:** COMPLETE (code + DDL offline; execute on Databricks after Bronze data exists)

## Purpose

Clean, validate, normalize Bronze payloads into typed Silver entities, quarantine failures, and correlate related signals around high/critical alert anchors.

## Artifacts

| Artifact | Path |
|---|---|
| DDL | `databricks/sql/silver/001_silver_tables.sql` |
| Contracts | `docs/data-contracts/silver.md` |
| Logic | `databricks/src/autoresolve_dbx/silver/` |
| Notebook | `databricks/notebooks/silver_transform.py` |
| Pipeline entry | `databricks/pipelines/silver/` |

## Processing flow

```
bronze.raw_*  →  parse JSON  →  normalize fields  →  expectations
                      ├─ pass → silver.normalized_* / deployment_events
                      └─ fail → silver.data_quality_quarantine
normalized_*  →  correlate (±window around alert anchors)
                      → silver.correlated_signals
```

## Workspace run

1. Apply Silver DDL.
2. Ensure Bronze tables have data (Phase 5).
3. Run `silver_transform` notebook (`env`, `correlation_window_minutes`).
4. Validate row counts and quarantine reasons.

## Scaling note

`run_silver_transform_spark` uses a collect→process→append pattern suitable for early environments and unit-tested pure logic. For large prod volumes, replace the collect path with distributed `mapInPandas` / DLT while keeping the same `normalize`/`validate`/`correlate` functions.

## Next

Phase 7 — Gold incident summaries and RCA marts.
