# Bronze Layer (Phase 5)

**Status:** COMPLETE (code + DDL offline; execute Auto Loader on Databricks workspace)

## Purpose

Ingest raw telemetry from UC Volume landing paths into append-only Bronze Delta tables using Auto Loader, with ingest metadata and quarantine for bad files.

## Artifacts

| Artifact | Path |
|---|---|
| Table DDL | `databricks/sql/bronze/001_raw_tables.sql` |
| Contracts | `docs/data-contracts/bronze.md` |
| Plan/options/ingest | `databricks/src/autoresolve_dbx/bronze/` |
| Notebook | `databricks/notebooks/bronze_ingest.py` |
| Sample files | `databricks/sample_data/bronze/` |

## Run (workspace)

1. Ensure Phase 4 UC + volumes exist.
2. Apply `databricks/sql/bronze/001_raw_tables.sql`.
3. Copy sample (or real) files into `/Volumes/autoresolve_{env}/bronze/landing/{source}/`.
4. Run notebook `bronze_ingest` with widgets `env`, `domain=all`, `format=text`.
5. Validate: `SELECT COUNT(*) FROM autoresolve_{env}.bronze.raw_logs`.

## Design notes

- Default format is **text** so each line/file body is stored verbatim in `raw_payload`.
- `trigger(availableNow=True)` fits scheduled Workflow jobs without unbounded streams.
- `badRecordsPath` points under `bronze.quarantine/{domain}/{batch_id}`.
- Ops table `ops.bronze_quarantine_files` stores quarantine metadata events.

## Next

Phase 6 — Silver cleaning, validation, normalization, correlation.
