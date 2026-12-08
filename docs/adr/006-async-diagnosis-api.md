# ADR-006: Asynchronous Diagnosis API

**Status:** Accepted  
**Date:** 2026-08-10  
**Phase:** 2

## Context

RAG retrieval + LLM generation can exceed interactive HTTP budgets (see `docs/engineering/sla-slo.md`). A synchronous-only POST would cause gateway timeouts and poor UX under load.

## Decision

- `POST /api/v1/incidents/{incident_id}/diagnosis` creates a queued diagnosis and returns **202 Accepted** with `diagnosis_id`.
- Workers (in-process task queue for v1, replaceable with external queue later) execute retrieval + LLM + persistence.
- Clients poll `GET /api/v1/incidents/{incident_id}/diagnosis/{diagnosis_id}` until `succeeded` or `failed`.
- Support `Idempotency-Key` on POST.
- Synchronous short-circuit is allowed **only** in automated tests or explicit dev flags — not the default production path.

## Consequences

- Aligns with p95 diagnosis time-to-result SLO (tens of seconds) without holding HTTP workers.
- Requires status model (`queued|running|succeeded|failed`) and worker supervision/metrics.
- Frontend must implement polling or deferred query refresh (React Query).
