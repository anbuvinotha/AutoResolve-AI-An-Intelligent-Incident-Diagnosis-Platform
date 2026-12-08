# SLAs / SLOs / Latency Budgets

**Status:** Phase 2 baseline targets  
**Note:** Targets guide design and alerting. Environment-specific overrides belong in config, not code forks.

## Service Level Objectives (v1)

| Service | SLO | Measurement |
|---|---|---|
| API availability (non-diagnosis routes) | 99.5% monthly | Successful non-5xx / probes excluding planned maintenance |
| Auth login success (excluding bad credentials) | 99.5% | 5xx or dependency failures only |
| Diagnosis completion success | 95% of accepted requests succeed within SLO window | Exclude client cancel |
| Gold freshness (incident_summary vs Bronze) | ≤ 15 minutes p95 lag in prod | Pipeline watermark metrics |
| Vector index freshness vs Gold corpus | ≤ 60 minutes p95 lag in prod | Embedding/sync job metrics |

## Latency Budgets

| Operation | Target (prod) | Notes |
|---|---|---|
| `GET /health/*` | p95 ≤ 100 ms | Process-local; readiness may be higher if dependency ping enabled |
| `POST /auth/login` | p95 ≤ 500 ms | Includes password verify |
| `GET /incidents` | p95 ≤ 1.0 s | Warehouse/SQL path; use pagination |
| `GET /incidents/{id}` | p95 ≤ 1.0 s | |
| Diagnosis **queue accept** (`POST` → 202) | p95 ≤ 300 ms | Persist request only |
| Diagnosis **time-to-result** (queued → succeeded) | p95 ≤ 45 s; p99 ≤ 120 s | RAG + LLM; async UX |
| Feedback `POST` | p95 ≤ 500 ms | Postgres write |

Local/dev budgets may be looser; document overrides in env config.

**Monitoring hooks (Phase 17):** scrape `GET /metrics`, follow [`monitoring-phase17.md`](monitoring-phase17.md), [`pipeline-monitoring.md`](pipeline-monitoring.md), and [`alerting-recommendations.md`](alerting-recommendations.md).

## Capacity & Concurrency Guidance

- Diagnosis endpoint: rate-limit per user and per incident to protect Model Serving quotas.
- Default max concurrent diagnosis workers sized via config (`DIAGNOSIS_MAX_WORKERS`).
- Warehouse query concurrency isolated from job clusters where possible.

## Error Budgets & Response

| Condition | Response |
|---|---|
| API error budget burn rapid | Freeze risky deploys; page platform on-call |
| Diagnosis p95 > budget for 2 consecutive intervals | Shed load (queue delay messaging); check Serving/VS |
| Gold lag > 2× freshness SLO | Alert pipeline owners; UI shows “data as of” watermark |

## Degradation Policy

See architecture §18. Prefer partial service (browse incidents without new diagnoses) over total outage when LLM/Vector Search is unavailable.
