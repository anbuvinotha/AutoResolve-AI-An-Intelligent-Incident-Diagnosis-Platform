# Load / latency probe notes (Phase 21)

**Status:** documented stub — not a CI gate.

Use these as manual / staging checks against the Compose or deployed API. Budgets come from [`sla-slo.md`](sla-slo.md).

## Smoke (required for local parity)

```bash
# Against running Compose/API
python infra/scripts/smoke-api.py
API_BASE_URL=http://localhost:8000 python infra/scripts/smoke-api.py
```

Offline equivalent (no Docker): `pytest tests/smoke -q` from repo root after installing the backend.

## Suggested load checks (manual)

| Check | Tooling idea | Pass bar (prod targets) |
|---|---|---|
| Health | `hey` / `ab` against `/health/live` | p95 ≤ 100 ms |
| Login | 10–20 concurrent `POST /auth/login` | p95 ≤ 500 ms; no 5xx |
| List incidents | authenticated `GET /incidents` | p95 ≤ 1.0 s |
| Diagnosis accept | engineer `POST .../diagnosis` | p95 ≤ 300 ms to 202 |
| Diagnosis complete | poll until terminal | p95 ≤ 45 s (heuristic/offline will be faster) |

Example (if `hey` is installed):

```bash
hey -n 200 -c 10 http://localhost:8000/health/live
```

Do **not** point aggressive load at shared Databricks Model Serving / Vector Search without quota review.

## CI posture

Phase 21 gates = unit/integration/contracts/smoke + coverage floors. Load remains operator-run until a dedicated staging job exists (optional Phase 22).
