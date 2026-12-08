# FastAPI (Phase 13)

**Status:** COMPLETE

## Purpose

Expose incident browse + async diagnosis APIs (ADR-006) over FastAPI with Clean Architecture wiring, OpenAPI, and diagnosis persistence (ADR-005).

## Endpoints

| Method | Path | Notes |
|---|---|---|
| GET | `/health/live` | Liveness |
| GET | `/health/ready` | Container (+ DB when SQL engine present) |
| GET | `/api/v1/incidents` | List incidents |
| GET | `/api/v1/incidents/{id}` | Incident detail |
| POST | `/api/v1/incidents/{id}/diagnosis` | **202** queue; `Idempotency-Key` supported |
| GET | `/api/v1/incidents/{id}/diagnosis` | List diagnoses |
| GET | `/api/v1/incidents/{id}/diagnosis/{diagnosis_id}` | Poll status/result |

Auth/JWT is **Phase 15** — routes are intentionally open in v1 local/dev.

## Runtime wiring

- `AppContainer` composes IncidentService, DiagnosisOrchestrator, RagService, LLM client, DiagnosisWorker
- Local/test default: in-memory diagnosis ledger + seed incidents + heuristic LLM + memory retriever
- Production-oriented: `PERSISTENCE_BACKEND=sql`, `INCIDENT_BACKEND=warehouse`, Model Serving / Vector Search when configured
- Alembic: `backend/alembic/versions/001_diagnosis_requests.py`

## Error envelope

```json
{ "code": "...", "message": "...", "details": {}, "request_id": "..." }
```

`X-Request-Id` is echoed on responses.

## Artifacts

| Area | Path |
|---|---|
| App entry | `backend/src/autoresolve/api/main.py` |
| Routes | `backend/src/autoresolve/api/routes/incidents.py` |
| Container | `backend/src/autoresolve/api/container.py` |
| Worker | `backend/src/autoresolve/application/workers/diagnosis_worker.py` |
| ORM | `backend/src/autoresolve/infrastructure/db/` |

## Next

Phase 14 — React Dashboard consuming these APIs — **COMPLETE**  
(`docs/engineering/react-dashboard-phase14.md`). Next: Phase 15 Authentication.
