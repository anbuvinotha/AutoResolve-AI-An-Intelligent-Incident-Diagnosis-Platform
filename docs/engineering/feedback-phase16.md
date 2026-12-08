# Feedback System (Phase 16)

**Status:** COMPLETE

## Purpose

Capture engineer diagnosis feedback in PostgreSQL (API SoR), expose REST APIs, and sync to `gold.engineer_feedback` for knowledge curation (approval-gated).

## API

| Method | Path | Auth |
|---|---|---|
| POST | `/api/v1/feedback` | engineer+ |
| GET | `/api/v1/feedback` | viewer+ (filter by incident/diagnosis) |
| GET | `/api/v1/feedback/unsynced` | admin |
| POST | `/api/v1/feedback/mark-synced` | admin |

### Payload

```json
{
  "incident_id": "...",
  "diagnosis_id": "...",
  "rating": "agree|disagree|partial",
  "corrected_root_cause": "optional",
  "notes": "optional"
}
```

`service_id` / `environment` are enriched from the incident at submit time.

## Gold sync path

```
POST /feedback (Postgres, synced_at=null)
  → admin GET /feedback/unsynced
  → databricks/notebooks/feedback_sync.py (MERGE gold.engineer_feedback)
  → admin POST /feedback/mark-synced
  → knowledge_ingest (Phase 8) builds unapproved articles when
      rating ∈ {agree, partial} AND corrected_root_cause present
```

Helpers: `autoresolve_dbx.feedback.to_gold_feedback_rows`  
DDL: `databricks/sql/gold/001_gold_tables.sql` (+ `003_engineer_feedback_sync.sql` for existing workspaces)

## Frontend

`FeedbackForm` posts to the API (agree / partial / disagree + correction + notes).

## Artifacts

| Area | Path |
|---|---|
| Service | `backend/.../application/services/feedback.py` |
| ORM / Alembic | `models_feedback.py`, `003_feedback.py` |
| Routes | `backend/.../api/routes/feedback.py` |
| Sync | `databricks/src/autoresolve_dbx/feedback/` |
| Notebook | `databricks/notebooks/feedback_sync.py` |
| UI | `frontend/src/features/feedback/` |

## Next

Phase 17 — Monitoring. **COMPLETE** — see `monitoring-phase17.md`. Next: Phase 18 MLflow.
