# Monitoring (Phase 17)

**Status:** COMPLETE

## Purpose

Provide API observability hooks (structured access logs + Prometheus metrics), strengthen health readiness checks, and document pipeline monitoring + alerting recommendations tied to SLOs.

## API / process hooks

| Endpoint | Auth | Purpose |
|---|---|---|
| `GET /health/live` | none | Process up |
| `GET /health/ready` | none | Container + optional Postgres; optional Databricks credential gate (`HEALTH_CHECK_DATABRICKS`) |
| `GET /metrics` | none | Prometheus scrape (`METRICS_ENABLED`) |

### Access logs

`ObservabilityMiddleware` emits JSON `http_request` events with `request_id`, `method`, `path`, `status`, `duration_ms`. `X-Request-Id` is echoed on responses and bound into structlog contextvars (FR-O2).

### Prometheus series

| Metric | Labels | Meaning |
|---|---|---|
| `autoresolve_http_requests_total` | method, path, status | Request count (IDs collapsed to `:id`) |
| `autoresolve_http_request_duration_seconds` | method, path | Latency histogram |
| `autoresolve_diagnosis_runs_total` | status | Worker completions |
| `autoresolve_diagnosis_duration_seconds` | status | Diagnosis latency |
| `autoresolve_rag_retrievals_total` | outcome=hit\|miss | Retrieval hit rate |
| `autoresolve_rag_evidence_count` | — | Packed evidence size |
| `autoresolve_diagnosis_queue_depth` | — | In-process queue gauge |

Dashboard tip: scrape `/metrics` into Prometheus / Grafana Cloud / Datadog agent; panel diagnosis p95 against `docs/engineering/sla-slo.md` (45s).

## Pipeline monitoring

See [`pipeline-monitoring.md`](pipeline-monitoring.md) and SQL helpers in `autoresolve_dbx.ops.monitoring`.

## Alerting

See [`alerting-recommendations.md`](alerting-recommendations.md).

## Config

| Env | Default | Notes |
|---|---|---|
| `METRICS_ENABLED` | `true` | Disable to omit `/metrics` |
| `HEALTH_CHECK_DATABRICKS` | `false` | When true, readiness requires host+token |
| `LOG_LEVEL` | `INFO` | Health/metrics access logs are DEBUG |

## Artifacts

| Area | Path |
|---|---|
| Metrics registry | `backend/.../core/metrics.py` |
| Middleware | `backend/.../api/middleware.py` |
| Routes | `health.py`, `metrics.py` |
| Pipeline SQL helpers | `databricks/.../ops/monitoring.py` |
| Docs | this file, pipeline-monitoring, alerting-recommendations |

## Next

Phase 18 — MLflow. **COMPLETE** — see `mlflow-phase18.md`. Next: Phase 19 Docker.
