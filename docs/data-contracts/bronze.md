# Bronze Data Contracts

**Phase:** 5  
**Catalog pattern:** `autoresolve_{env}.bronze.*`

## Tables

| Table | Landing source dir | Description |
|---|---|---|
| `raw_logs` | `landing/logs/` | Raw log lines/objects |
| `raw_metrics` | `landing/metrics/` | Raw metric payloads |
| `raw_alerts` | `landing/alerts/` | Raw alert payloads |
| `raw_deployment_events` | `landing/deployments/` | Raw deploy/change payloads |

## Common columns

| Column | Type | Null | Description |
|---|---|---|---|
| `raw_payload` | STRING | NO | Full raw record (text line or JSON string). No business transform. |
| `_ingested_at` | TIMESTAMP | NO | UTC ingest time (`current_timestamp()`) |
| `_source_system` | STRING | NO | Exporter/system identity (configurable per source) |
| `_source_file` | STRING | YES | Auto Loader `_metadata.file_path` |
| `_batch_id` | STRING | NO | Batch id for the ingest run |

## Ops quarantine metadata

Table: `autoresolve_{env}.ops.bronze_quarantine_files`

| Column | Type | Description |
|---|---|---|
| `quarantine_id` | STRING | Unique event id |
| `source_domain` | STRING | `logs\|metrics\|alerts\|deployments` |
| `source_file` | STRING | Origin path when known |
| `quarantine_path` | STRING | Path under quarantine volume |
| `reason_code` | STRING | e.g. `unreadable_file`, `autoloader_rescue` |
| `reason_detail` | STRING | Detail |
| `batch_id` | STRING | Ingest batch |
| `recorded_at` | TIMESTAMP | Event time |

## Invariants

1. Bronze tables are **append-only** for normal operations.
2. Do not normalize service names or severities in Bronze (Silver responsibility).
3. Replay root is Bronze + landing files (and quarantine for rejects).
4. CDF enabled for downstream incremental processing.
