# Alerting Recommendations

**Status:** Phase 17  
**Anchors:** [`sla-slo.md`](sla-slo.md), [`monitoring-phase17.md`](monitoring-phase17.md)

These are **recommendations**, not wired Alertmanager rules in-repo. Map them into your org’s Prometheus / Databricks / cloud alerting stack.

## Severity model

| Sev | Meaning | Response |
|---|---|---|
| Sev-1 | User-facing outage or rapid error-budget burn | Page platform on-call |
| Sev-2 | Diagnosis / pipeline degraded vs SLO | Page within business hours or follow runbook |
| Sev-3 | Early warning / backlog | Ticket; next business day |

## Suggested alerts

| Alert | Condition (starting point) | Sev | Owner |
|---|---|---|---|
| API down | `up{job="autoresolve-api"} == 0` for 2m **or** ready probe failing | Sev-1 | Platform |
| API 5xx burn | `rate(autoresolve_http_requests_total{status=~"5.."}[5m])` high vs total (>2% for 10m) | Sev-1 | Platform |
| Auth dependency | Login 5xx (exclude 401) elevated 10m | Sev-2 | Platform |
| Diagnosis latency | `histogram_quantile(0.95, autoresolve_diagnosis_duration_seconds)` > 45s for 2 consecutive 5m windows | Sev-2 | AIOps |
| Diagnosis failures | `rate(...diagnosis_runs_total{status="failed"}[15m])` > 20% of runs | Sev-2 | AIOps |
| RAG miss spike | hit rate (`hit/(hit+miss)`) < 50% for 30m while traffic present | Sev-3 | AIOps |
| Queue depth | `autoresolve_diagnosis_queue_depth` > `2 * DIAGNOSIS_MAX_WORKERS` for 10m | Sev-2 | AIOps |
| Gold lag | freshness SQL `stale=true` for 2 consecutive checks | Sev-2 | Data Eng |
| Quarantine surge | 24h quarantine count > 3× 7-day baseline | Sev-3 | Data Eng |
| Vector lag | sync watermark age > 60m | Sev-2 | Data Eng |
| Workflow failure | Databricks job `on_failure` | Sev-2 | Data Eng |
| Feedback backlog | unsynced count > 500 for 24h | Sev-3 | Knowledge ops |

## PromQL sketches

```promql
# HTTP error ratio (5m)
sum(rate(autoresolve_http_requests_total{status=~"5.."}[5m]))
/
sum(rate(autoresolve_http_requests_total[5m]))

# Diagnosis p95 seconds
histogram_quantile(
  0.95,
  sum(rate(autoresolve_diagnosis_duration_seconds_bucket[5m])) by (le, status)
)

# RAG hit rate
sum(rate(autoresolve_rag_retrievals_total{outcome="hit"}[30m]))
/
sum(rate(autoresolve_rag_retrievals_total[30m]))
```

## Error-budget responses (from SLOs)

| Condition | Response |
|---|---|
| API error budget burn rapid | Freeze risky deploys; page platform |
| Diagnosis p95 over budget 2 intervals | Queue messaging / shed load; check Serving + Vector Search |
| Gold lag > 2× freshness SLO | Alert pipeline owners; show data-as-of |

## Non-goals (Phase 17)

- Shipping a production Grafana dashboard JSON as the only source of truth  
- Replacing vendor APM (optional later)  
- Auto-paging from local Compose (use scrape + Alertmanager in shared envs)
