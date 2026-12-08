# Sequence Diagrams

**Status:** Phase 2  
**Related:** ADR-005, ADR-006, `docs/api/README.md`

## 1. Async Incident Diagnosis

```
Engineer          React SPA         FastAPI           PostgreSQL       Databricks        Vector Search      Model Serving
   │                 │                 │                  │                 │                  │                 │
   │  open incident  │                 │                  │                 │                  │                 │
   │────────────────►│ GET /incidents/{id}                │                 │                  │                 │
   │                 │────────────────►│                  │                 │                  │                 │
   │                 │                 │── SQL Warehouse read gold.incident_summary ──────────►│                 │
   │                 │◄────────────────│                  │                 │                  │                 │
   │  Run Diagnosis  │                 │                  │                 │                  │                 │
   │────────────────►│ POST /incidents/{id}/diagnosis     │                 │                  │                 │
   │                 │────────────────►│                  │                 │                  │                 │
   │                 │                 │ INSERT diagnosis_request (queued)  │                  │                 │
   │                 │                 │─────────────────►│                 │                  │                 │
   │                 │  202 + diagnosis_id                │                 │                  │                 │
   │                 │◄────────────────│                  │                 │                  │                 │
   │                 │                 │ (worker/async task)                │                  │                 │
   │                 │                 │── load incident context ──────────►│                  │                 │
   │                 │                 │── similarity search ─────────────────────────────────►│                 │
   │                 │                 │◄─────────────────────────────────────────────────────│                 │
   │                 │                 │── assemble prompt + call LLM ─────────────────────────────────────────►│
   │                 │                 │◄─────────────────────────────────────────────────────────────────────│
   │                 │                 │ UPSERT diagnosis_result (succeeded)│                  │                 │
   │                 │                 │─────────────────►│                 │                  │                 │
   │                 │                 │ log MLflow run   │                 │                  │                 │
   │  poll status    │ GET .../diagnosis/{id}             │                 │                  │                 │
   │────────────────►│────────────────►│ SELECT result ──►│                 │                  │                 │
   │◄────────────────│◄────────────────│                  │                 │                  │                 │
```

## 2. Feedback Closed Loop

```
Engineer → SPA → POST /feedback → PostgreSQL (feedback SoR)
                                      │
                                      ▼ (scheduled sync job)
                               gold.engineer_feedback
                                      │
                    ┌─────────────────┴─────────────────┐
                    ▼                                   ▼
         eval / quality metrics              curated knowledge_base update
         (MLflow / dashboards)               (approval-gated in v1)
```

## 3. Medallion Ingest (Batch/Micro-batch)

```
Source export → Landing files → Auto Loader → bronze.raw_*
      → DLT expectations → silver.normalized_* / quarantine
      → correlation → silver.correlated_signals
      → gold.incident_summary (+ RCA/knowledge maintenance jobs)
      → embedding job → Vector Search sync
```

## API Contract Notes

- `POST /incidents/{id}/diagnosis` returns **202 Accepted** with `diagnosis_id` and `status=queued|running`.
- `GET /incidents/{id}/diagnosis/{diagnosis_id}` returns `queued|running|succeeded|failed` plus result payload when succeeded.
- Idempotency-Key header recommended on POST to avoid duplicate work under client retries.
