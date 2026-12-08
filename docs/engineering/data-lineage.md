# Data Lineage

**Status:** Phase 2  
**Related:** `.cursor/architecture.md`, `docs/data-contracts/README.md`

## End-to-End Lineage

```
Telemetry Sources
  (logs / metrics / alerts / deployment events)
        │
        ▼
 Landing Zone (cloud files / UC Volume)
        │  Auto Loader
        ▼
 BRONZE (raw_* Delta, append-only)
        │  DLT / Workflows + expectations
        ▼
 SILVER (normalized_* + correlated_signals + quarantine)
        │  aggregation / incident rules
        ▼
 GOLD
  ├─ incident_summary ───────────────► FastAPI read (SQL Warehouse)
  ├─ historical_rca ──┐
  ├─ knowledge_base ──┼─► Embedding job ► embedding tables ► Vector Search index
  └─ engineer_feedback◄── sync from PostgreSQL feedback
                                      │
                                      ▼
                         RAG retriever (top-k + filters)
                                      │
                                      ▼
                         Prompt assembly + Model Serving (LLM)
                                      │
                                      ▼
                         PostgreSQL diagnosis_request / diagnosis_result
                                      │
                                      ▼
                         React Dashboard ◄── FastAPI
```

## System-of-Record Matrix

| Data | System of Record | Consumers |
|---|---|---|
| Raw & curated telemetry | Databricks Delta (Bronze/Silver/Gold) | Pipelines, Warehouse, embeddings |
| Users / credentials / sessions | PostgreSQL | FastAPI auth |
| Feedback submissions | PostgreSQL (then synced to Gold) | API, Gold analytics, eval sets |
| Diagnosis requests & results (API) | PostgreSQL | API, UI polling |
| Promoted / historical RCA corpus | Databricks Gold | Vector Search, RAG, analytics |
| Model/prompt experiment metadata | MLflow | Platform / reliability |

## Lineage Identifiers

Propagate where available:

| ID | Purpose |
|---|---|
| `_batch_id` | Ingest batch |
| `_source_file` | Auto Loader file provenance |
| `signal_id` | Silver normalized event identity |
| `incident_id` | Gold incident identity (stable UUID) |
| `diagnosis_id` | API diagnosis result identity |
| `request_id` / `correlation_id` | HTTP and log correlation |
| `mlflow_run_id` | Model/prompt run linkage |
| `embedding_version` / `index_version` | Retrieval provenance |

## Replay & Audit

- Bronze is the replay source for pipeline recomputation.
- Quarantine tables retain rejected Silver records with reason codes.
- Diagnosis rows store evidence references (table + keys + content hash), not only free text.
- Feedback updates never silently mutate historical diagnosis rows; corrections are append-only related records.
