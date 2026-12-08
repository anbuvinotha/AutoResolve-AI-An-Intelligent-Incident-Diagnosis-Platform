# System Context

## Context Diagram (C4 Level 1)

```
┌──────────────┐     HTTPS/JWT      ┌────────────────────┐
│ On-call /    │ ─────────────────► │ AutoResolve AI     │
│ Platform     │ ◄───────────────── │ (API + Dashboard)  │
│ Engineers    │   Incidents/RCA UI │                    │
└──────────────┘                    └─────────┬──────────┘
                                              │
                    ┌─────────────────────────┼─────────────────────────┐
                    ▼                         ▼                         ▼
           ┌────────────────┐      ┌──────────────────┐      ┌─────────────────┐
           │  PostgreSQL    │      │ Databricks       │      │ Model Serving   │
           │  (app state)   │      │ Lakehouse + VS   │      │ (LLM endpoint)  │
           └────────────────┘      └────────┬─────────┘      └─────────────────┘
                                            │
                                   ┌────────▼─────────┐
                                   │ Telemetry sources│
                                   │ logs/metrics/    │
                                   │ alerts/deploys   │
                                   └──────────────────┘
```

## Containers (C4 Level 2)

| Container | Responsibility |
|---|---|
| React SPA | Operator UI |
| FastAPI | Auth, orchestration, diagnosis API |
| PostgreSQL | Users, feedback, audit |
| Databricks Jobs/DLT | Medallion + embeddings |
| Vector Search | Semantic retrieval |
| Model Serving | LLM diagnosis generation |
| MLflow | Experiment/model governance |

## Trust Boundaries

- Public browser → API (TLS + JWT)
- API → Postgres (private network)
- API → Databricks / Serving (service principal / PAT via secrets manager)
- Ingest landing zone → Bronze (controlled storage + UC)
