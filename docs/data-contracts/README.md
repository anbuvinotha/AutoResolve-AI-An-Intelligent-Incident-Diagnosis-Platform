# Data Contracts Index

Authoritative column-level contracts:

- Bronze (Phase 5): [bronze.md](bronze.md)
- Silver (Phase 6): [silver.md](silver.md)
- Gold (Phase 7): [gold.md](gold.md)

This index locks **logical entities** and ownership.

## Naming

Unity Catalog pattern: `autoresolve_{env}.{layer}.{table}`

Example: `autoresolve_dev.bronze.raw_logs`

Layers/schemas: `bronze`, `silver`, `gold`, `ai`, `ops` (see architecture §4.0).

## Logical Contracts

### Bronze

| Table | Description | Keys / Partitioning (planned) |
|---|---|---|
| `raw_logs` | Raw log payloads | `_ingested_at`, service hints |
| `raw_metrics` | Raw metric points/series | `_ingested_at` |
| `raw_alerts` | Raw alert events | `_ingested_at` |
| `raw_deployment_events` | Raw deploy/change events | `_ingested_at` |

Common Bronze columns: `raw_payload`, `_ingested_at`, `_source_system`, `_source_file`, `_batch_id`.

Full contract: [bronze.md](bronze.md).

### Silver

| Table | Description |
|---|---|
| `normalized_logs` | Typed log events |
| `normalized_metrics` | Typed metrics |
| `normalized_alerts` | Typed alerts |
| `deployment_events` | Typed deploys |
| `correlated_signals` | Windowed joins across signals |
| `data_quality_quarantine` | Failed expectations |

Full contract: [silver.md](silver.md).

### Gold

| Table | Description |
|---|---|
| `incident_summary` | Canonical incidents for API/UI |
| `historical_rca` | Past RCA records |
| `knowledge_base` | Playbooks / curated knowledge |
| `engineer_feedback` | Feedback serving mart (from app sync) |

Full contract: [gold.md](gold.md).

### AI

| Table | Description |
|---|---|
| `embedding_documents` | Chunked corpus text + metadata + embedding vectors / sync keys |
| `embedding_job_watermark` | Incremental embedding progress |

Full contract: [embeddings.md](embeddings.md).

## Change Policy

Breaking changes require: dual-publish period or versioned view, ADR if systemic, and updates here.
