# Gold Layer (Phase 7)

**Status:** COMPLETE (DDL + publish logic offline; execute after Silver data exists)

## Purpose

Materialize API/UI-serving Gold marts:

- `incident_summary` — canonical incidents from Silver correlation + alerts
- `historical_rca` — heuristic `system_draft` RCA rows (not LLM)
- DDL shells for `knowledge_base` (Phase 8) and `engineer_feedback` (Phase 16 sync)

## Artifacts

| Artifact | Path |
|---|---|
| DDL | `databricks/sql/gold/001_gold_tables.sql` |
| Contracts | `docs/data-contracts/gold.md` |
| Logic | `databricks/src/autoresolve_dbx/gold/` |
| Notebook | `databricks/notebooks/gold_publish.py` |

## Identity

`incident_id = UUID5(service_id, environment, anchor_signal_id)` for idempotent republish.

## Workspace run

1. Apply Gold DDL.
2. Ensure Silver `correlated_signals` + `normalized_alerts` are populated.
3. Run `gold_publish` notebook.
4. Validate: `SELECT * FROM autoresolve_{env}.gold.incident_summary`.

## Next

Phase 8 — Historical Knowledge Base curation into `gold.knowledge_base`.
