# API Surface

Base path: `/api/v1`  
OpenAPI: `/openapi.json` (enabled for local/test/debug)  
Auth: `docs/engineering/auth-phase15.md`

## Public / Infra

| Method | Path | Description | Auth |
|---|---|---|---|
| GET | `/health/live` | Liveness | None |
| GET | `/health/ready` | Readiness (checks map; optional Databricks gate) | None |
| GET | `/metrics` | Prometheus scrape | None (`METRICS_ENABLED`) |

## Auth (Phase 15)

| Method | Path | Description | Auth |
|---|---|---|---|
| POST | `/auth/login` | Issue access + refresh JWT | None |
| POST | `/auth/refresh` | Rotate refresh + new access | Refresh token |
| GET | `/auth/me` | Current principal | JWT |

## Incidents (JWT required)

| Method | Path | Description | Auth |
|---|---|---|---|
| GET | `/incidents` | List incidents | viewer+ |
| GET | `/incidents/{incident_id}` | Incident detail | viewer+ |
| POST | `/incidents/{incident_id}/diagnosis` | Queue diagnosis (**202**) | engineer+ |
| GET | `/incidents/{incident_id}/diagnosis` | List diagnoses | viewer+ |
| GET | `/incidents/{incident_id}/diagnosis/{diagnosis_id}` | Diagnosis status/detail | viewer+ |

## Feedback (Phase 16)

| Method | Path | Description | Auth |
|---|---|---|---|
| POST | `/feedback` | Submit feedback on a diagnosis | engineer+ |
| GET | `/feedback` | List feedback (filter by incident/diagnosis) | viewer+ |
| GET | `/feedback/unsynced` | Export rows pending Gold sync | admin |
| POST | `/feedback/mark-synced` | Mark feedback ids as synced | admin |

Details: [`docs/engineering/feedback-phase16.md`](../engineering/feedback-phase16.md)

## Admin (Phase 15 / 18)

| Method | Path | Description | Auth |
|---|---|---|---|
| GET | `/admin/users` | List users | admin |
| POST | `/admin/users` | Provision user | admin |
| GET | `/admin/mlflow/models` | List registered prompt/model versions | admin |
| POST | `/admin/mlflow/models/register` | Register a version | admin |
| POST | `/admin/mlflow/models/promote` | Promote to Staging/Production/Archived | admin |

MLflow details: [`docs/engineering/mlflow-phase18.md`](../engineering/mlflow-phase18.md)

## Error Envelope

```json
{
  "code": "string",
  "message": "string",
  "details": {},
  "request_id": "uuid"
}
```
