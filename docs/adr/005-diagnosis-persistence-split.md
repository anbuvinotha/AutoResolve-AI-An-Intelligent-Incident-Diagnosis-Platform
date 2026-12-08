# ADR-005: Diagnosis Persistence Split (Postgres API SoR + Gold Analytics)

**Status:** Accepted  
**Date:** 2026-08-10  
**Phase:** 2

## Context

Phase 1 architecture called diagnosis storage an “optional cache / request ledger,” which is too ambiguous for implementation. The API needs durable status for async polling; the lakehouse needs RCA corpora for RAG and analytics.

## Decision

1. **PostgreSQL** is the system of record for `diagnosis_request` and `diagnosis_result` served by the API/UI (status, payload, actor, timings, versions, MLflow run id).
2. **Databricks Gold** (`historical_rca`, and related knowledge updates) is the analytical / retrieval corpus, populated by governed jobs when diagnoses are accepted, promoted, or otherwise curated — not by synchronous user-request path writes to Bronze/Silver.
3. Evidence references in Postgres point at lakehouse identities (table, keys, hashes) for provenance.

## Consequences

- Clear API polling semantics without coupling UX to job cluster latency beyond the worker.
- Requires a promotion/sync path (documented in lineage) so RAG corpus stays current.
- Avoids using Delta tables as a low-latency status store for interactive UX.
