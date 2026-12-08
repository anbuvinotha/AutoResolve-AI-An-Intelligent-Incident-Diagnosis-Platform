# Silver Data Contracts

**Phase:** 6  
**Catalog pattern:** `autoresolve_{env}.silver.*`

## Tables

| Table | Description |
|---|---|
| `normalized_logs` | Cleaned/normalized log events |
| `normalized_metrics` | Cleaned/normalized metrics |
| `normalized_alerts` | Cleaned/normalized alerts |
| `deployment_events` | Cleaned/normalized deploy/change events |
| `correlated_signals` | Related signals joined to alert anchors in a time window |
| `data_quality_quarantine` | Failed validation expectations |

## Shared normalized fields

| Column | Type | Description |
|---|---|---|
| `signal_id` | STRING | Stable hash id for the normalized row |
| `service_id` | STRING | Canonical service identifier (lowercased) |
| `environment` | STRING | Canonical env (`prod\|staging\|dev\|local\|...`) |
| `event_time` | TIMESTAMP | Event time (UTC) |
| `trace_id` / `correlation_id` | STRING | Optional distributed-trace keys |
| `raw_payload` | STRING | Original bronze payload retained for audit |
| `bronze_batch_id` | STRING | Provenance to bronze ingest batch |
| `_processed_at` | TIMESTAMP | Silver processing time |

## Severity enum (canonical)

`critical` | `high` | `medium` | `low` | `info` | `unknown`

Log `level` mapping examples: `ERROR/FATAL`→`critical`/`high`, `WARN`→`medium`, `INFO/DEBUG`→`info`.

## Correlation

- **Anchor:** `normalized_alerts` rows with severity in configured set (default: `critical`,`high`).
- **Keys:** `service_id` + `environment` (+ `trace_id`/`correlation_id` when present on both sides).
- **Window:** ±`INCIDENT_CORRELATION_WINDOW_MINUTES` (default 15) around anchor `event_time`.
- **Related types:** `log` | `metric` | `deployment` | `alert` (supporting alerts in-window).

## Expectations (validation)

| Rule | Applies | On failure |
|---|---|---|
| `service_id` present | all | quarantine `missing_service_id` |
| `event_time` parseable | all | quarantine `invalid_event_time` |
| `environment` present | all | quarantine `missing_environment` (defaulted to `unknown` only when allow_default_env=true) |
| alert `severity` canonical | alerts | quarantine `invalid_severity` |
| metric `metric_name` present | metrics | quarantine `missing_metric_name` |
| JSON parseable payload | all | quarantine `invalid_json` |

## Invariants

1. Silver never mutates Bronze.
2. Failed expectations go to `data_quality_quarantine` (not silently dropped).
3. `correlated_signals` is rebuildable from normalized tables.
