# Pipeline Monitoring

**Status:** Phase 17  
**Related SLOs:** [`sla-slo.md`](sla-slo.md)

## What to watch

| Signal | Source | Healthy signal |
|---|---|---|
| Medallion Workflow run | Databricks Jobs UI / API | Success every schedule interval (15m default) |
| Bronze quarantine volume | `ops.bronze_quarantine_files` | Low / stable 24h count |
| Silver expectation failures | DLT / notebook expectations | No sustained spike in quarantine reasons |
| Gold freshness | `gold.incident_summary._processed_at` | p95 lag ≤ 15 minutes (prod) |
| Embedding watermark | `ai.embedding_job_watermark` | Recent `succeeded` rows |
| Vector Search sync | `ai.vector_search_sync_watermark` | Lag ≤ 60 minutes vs Gold corpus |
| Feedback sync backlog | API `GET /feedback/unsynced` | Bounded admin backlog |

## SQL probes

Helpers (copy into SQL Warehouse / notebook widgets):

```python
from autoresolve_dbx.ops import (
    bronze_quarantine_count_sql,
    embedding_watermark_sql,
    gold_freshness_sql,
    vector_search_watermark_sql,
)

print(gold_freshness_sql("dev", lag_minutes=15))
print(bronze_quarantine_count_sql("dev"))
print(embedding_watermark_sql("dev"))
print(vector_search_watermark_sql("dev"))
```

## Workflow notifications

`databricks/jobs/medallion_orchestration.json` includes `email_notifications.on_failure`.  
Fill recipients (or map via `recommended_job_notifications()` template) before unpausing the schedule in shared environments.

Recommended:

1. **on_failure** → pipeline on-call distribution list  
2. Optional webhook → paging provider (PagerDuty/Opsgenie) via Databricks notification destinations  
3. Keep `max_concurrent_runs: 1` to avoid overlapping lag confusion

## Operator checklist (daily / after deploy)

1. Last medallion run succeeded; duration within historical band.  
2. `gold_freshness_sql` → `stale = false`.  
3. Quarantine 24h count not trending up sharply.  
4. Vector sync watermark newer than Gold corpus watermark by ≤ 60m.  
5. API `/health/ready` and diagnosis success rate from Prometheus look healthy.

## UI degradation

When Gold lag > 2× SLO, prefer showing a “data as of” watermark in the ops console (future UX) rather than blocking browse. Diagnosis may still run against a stale corpus — surface retrieval age when available.
