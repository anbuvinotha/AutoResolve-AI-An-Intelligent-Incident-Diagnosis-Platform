# AutoResolve AI — Deep Dive (Technical End-to-End)

This document is the **technical companion** to `DICTIONARY.md`.  
It explains how the system was **designed**, **built**, and **deployed** across the full stack.

For a non-technical overview, read `DICTIONARY.md` first.

---

## Table of contents

1. [Product & problem statement](#1-product--problem-statement)
2. [Design principles & ADRs](#2-design-principles--adrs)
3. [System architecture](#3-system-architecture)
4. [Repository layout](#4-repository-layout)
5. [Data platform (Medallion on Databricks)](#5-data-platform-medallion-on-databricks)
6. [AI path (embeddings → vector search → RAG → LLM)](#6-ai-path-embeddings--vector-search--rag--llm)
7. [Backend (FastAPI clean architecture)](#7-backend-fastapi-clean-architecture)
8. [Frontend (React ops console)](#8-frontend-react-ops-console)
9. [Auth, RBAC, feedback loop](#9-auth-rbac-feedback-loop)
10. [Observability & MLflow](#10-observability--mlflow)
11. [How we built it (phase-by-phase)](#11-how-we-built-it-phase-by-phase)
12. [Local runtime & configuration](#12-local-runtime--configuration)
13. [Testing strategy](#13-testing-strategy)
14. [CI/CD](#14-cicd)
15. [Deployment & rollback](#15-deployment--rollback)
16. [Security model](#16-security-model)
17. [Degradation & offline-complete posture](#17-degradation--offline-complete-posture)
18. [Key references](#18-key-references)

---

## 1. Product & problem statement

AutoResolve AI diagnoses production incidents by:

1. Ingesting multi-source telemetry (logs, metrics, alerts, deployments)
2. Correlating signals into canonical incidents on a Databricks lakehouse
3. Retrieving similar historical knowledge via Vector Search (RAG)
4. Generating structured, evidence-backed LLM diagnoses
5. Exposing results through JWT-secured APIs and a React dashboard
6. Capturing engineer feedback for governed knowledge improvement

Authoritative product spec: `docs/Product_Blueprint.md`.

---

## 2. Design principles & ADRs

Architecture is decision-driven. Core ADRs:

| ADR | Decision |
|---|---|
| **ADR-001** | Medallion on Databricks (Bronze / Silver / Gold) for telemetry SoR |
| **ADR-002** | PostgreSQL for transactional app state (users, auth, feedback, diagnosis API SoR) |
| **ADR-003** | RAG via Databricks Vector Search + Model Serving |
| **ADR-004** | Clean Architecture for FastAPI (domain ports, adapters at edges) |
| **ADR-005** | Diagnosis persistence split: Postgres for API status/results; Gold for analytics |
| **ADR-006** | Async diagnosis API: `202 Accepted` + client poll |

Additional locked product rules:

- Feedback → knowledge is **approval-gated** (never auto-approve in v1)
- Diagnosis is **async** (LLM/RAG latency exceeds interactive HTTP budgets)
- Environment differences are **config-only** (no code forks)
- Cloud-missing work is delivered **offline-complete** (DDL, packages, mocks, docs)

---

## 3. System architecture

### Logical view

```
React SPA (JWT)
    ↓ HTTPS
FastAPI
  ├─ Auth / RBAC
  ├─ Incidents (read Gold via warehouse or memory adapter)
  ├─ Diagnosis orchestrator + in-process worker
  ├─ Feedback SoR (Postgres)
  ├─ Admin (users, MLflow registry)
  └─ Health / Prometheus metrics
    ↓                         ↓
PostgreSQL                 Databricks
(users, tokens,            (Medallion, KB, embeddings,
 feedback, diagnosis        Vector Search, Serving, MLflow)
 requests)
```

### Persistence split (critical design)

| Concern | System of record |
|---|---|
| Users, refresh tokens, audit | PostgreSQL |
| Feedback submissions | PostgreSQL → sync job → `gold.engineer_feedback` |
| Diagnosis request lifecycle (`queued/running/succeeded/failed`) | PostgreSQL |
| Incident analytical marts | Databricks Gold (`incident_summary`, …) |
| RAG corpus | Databricks `knowledge_base` / embedding docs + Vector Search index |

### Runtime sequence (diagnosis)

```
Engineer → POST /incidents/{id}/diagnosis
API → persist diagnosis_request (queued) → 202 {diagnosis_id}
Worker → load incident → RAG.build_context → LLM.generate → assemble payload
Worker → update diagnosis_result (succeeded|failed) + versions + mlflow_run_id
UI → poll GET .../diagnosis/{id} until terminal
Engineer → POST /feedback (engineer+)
Admin → export unsynced → Databricks MERGE → mark-synced
```

---

## 4. Repository layout

```
.
├── .cursor/                 # Rules, architecture, implementation plan
├── docs/                    # Blueprint, ADRs, engineering/ops runbooks
├── backend/                 # FastAPI app (src/autoresolve)
├── frontend/                # React + TS + Tailwind + React Query
├── databricks/              # autoresolve_dbx + SQL + notebooks + jobs
├── infra/                   # Dockerfiles, Compose, scripts
├── tests/                   # Cross-repo contracts + smoke
├── .github/workflows/       # CI + gated CD
├── DICTIONARY.md            # Simple guide
└── DEEP_DIVE.md             # This file
```

Backend package layering (`backend/src/autoresolve/`):

| Layer | Responsibility |
|---|---|
| `api/` | HTTP routes, schemas, middleware, DI container |
| `application/` | Use-cases / services / diagnosis worker |
| `domain/` | Entities, ports (protocols), auth helpers |
| `infrastructure/` | SQLAlchemy, Databricks clients, LLM, vector, MLflow adapters |
| `core/` | Settings, logging, metrics, errors |

Databricks package (`databricks/src/autoresolve_dbx/`): Bronze→Gold transforms, knowledge, embeddings, vector search, RAG packing, LLM assemble/parse, ops SQL helpers.

---

## 5. Data platform (Medallion on Databricks)

### Layers

| Layer | Role | Examples |
|---|---|---|
| **Bronze** | Raw ingest (Auto Loader), quarantine metadata | `raw_logs`, `raw_metrics`, `raw_alerts`, `raw_deployment_events` |
| **Silver** | Normalize, validate expectations, correlate | `normalized_*`, `correlated_signals`, DQ quarantine |
| **Gold** | Serving marts | `incident_summary`, `historical_rca`, `knowledge_base`, `engineer_feedback` |
| **AI** | Embedding docs + job watermarks + VS sync watermarks | `ai.embedding_documents`, sync tables |

### Orchestration

- Workflow JSON under `databricks/jobs/` (e.g. medallion Bronze→Silver→Gold)
- Schedules start **paused**; notifications templated for on-call
- Unity Catalog naming via `autoresolve_{env}.*`

### Knowledge curation (Phase 8 rules)

Sources into `knowledge_base`:

- Historical RCA
- Approved docs
- Feedback candidates (**unapproved** until human approval)

Invariant: feedback never becomes retrieval-ready automatically in v1.

---

## 6. AI path (embeddings → vector search → RAG → LLM)

### Embeddings

- Chunk knowledge articles
- Version embeddings (`EMBEDDING_VERSION`)
- Incremental jobs with watermarks

### Vector Search

- Index over embedding documents
- Metadata filters: `service_id`, `environment`, `approved`, embedding version
- Sync watermark for freshness SLOs

### RAG (`RagService`)

1. Build retrieval query from incident context
2. Search retriever (`fetch_k`)
3. Rank/pack within token/char budget
4. Emit citations + `prompt_payload` (retrieved text treated as **untrusted data**)

### LLM diagnosis (`DiagnosisService`)

1. Obtain RAG context
2. Call `LlmDiagnosisPort` (Model Serving **or** heuristic offline client)
3. Parse/normalize structured draft
4. Assemble architecture §5.1 payload:
   - `root_cause_hypothesis`, `confidence`, `evidence`, `recommended_actions`
   - `model_version`, `prompt_version`, `retriever_version`, optional `mlflow_run_id`
5. Persist via worker update

### Async contract (ADR-006)

- `POST` → **202** with `diagnosis_id`
- `GET` polls status until `succeeded` / `failed`
- In-process worker pool sized by `DIAGNOSIS_MAX_WORKERS` (v1)

---

## 7. Backend (FastAPI clean architecture)

### Configuration

`Settings` (Pydantic Settings) drives backends:

| Knob | Typical offline | Typical prod |
|---|---|---|
| `PERSISTENCE_BACKEND` | `memory` / Compose `sql` | `sql` |
| `INCIDENT_BACKEND` | `memory` | `warehouse` |
| `VECTOR_BACKEND` | `memory` | Vector Search adapter |
| `LLM_BACKEND` | `heuristic` | `serving` |
| `MLFLOW_BACKEND` | `memory` | `mlflow` |

### Major API surface (`/api/v1`)

| Area | Endpoints |
|---|---|
| Auth | `POST /auth/login`, `/auth/refresh`, `GET /auth/me` |
| Incidents | `GET /incidents`, `GET /incidents/{id}` |
| Diagnosis | `POST .../diagnosis` (202), list/get diagnosis |
| Feedback | `POST/GET /feedback`, admin unsynced + mark-synced |
| Admin | users CRUD-ish, MLflow register/promote |
| Infra | `/health/live`, `/health/ready`, `/metrics` |

### Cross-cutting

- `ObservabilityMiddleware`: `X-Request-Id`, JSON access logs, Prometheus HTTP metrics
- Error envelope: `{code, message, details, request_id}`
- Alembic migrations: `001_diagnosis` → `002_auth` → `003_feedback`
- Compose entrypoint: wait for DB → `alembic upgrade head` → uvicorn

---

## 8. Frontend (React ops console)

Stack: React 18, TypeScript, Vite, Tailwind, React Query, React Router.

### UX flows

1. **Login** → store tokens (sessionStorage for local/dev)
2. **RequireAuth / RequireRole** gates routes and actions
3. **Incident list/detail** from API
4. **Diagnosis panel** queues job and polls until terminal
5. **Feedback form** (engineer+) posts agree/partial/disagree + optional correction

### Compose networking

Production frontend image uses nginx that:

- Serves SPA assets
- Proxies `/api`, `/health`, `/metrics` to the API service
- Uses empty `VITE_API_BASE_URL` for same-origin calls

---

## 9. Auth, RBAC, feedback loop

### AuthN/Z

- Password hashing: argon2
- Access JWT + refresh rotation (server-side jti store)
- Roles: `viewer` < `engineer` < `admin` (`role_at_least`)

Seed users (non-prod): `admin@` / `engineer@` / `viewer@autoresolve.example.com`

### Feedback path

```
POST /feedback (Postgres, synced_at=null)
  → admin GET /feedback/unsynced
  → databricks/notebooks/feedback_sync.py MERGE gold.engineer_feedback
  → admin POST /feedback/mark-synced
  → knowledge ingest may create unapproved candidates
     when rating ∈ {agree, partial} AND corrected_root_cause present
```

---

## 10. Observability & MLflow

### Monitoring (Phase 17)

Prometheus series (examples):

- `autoresolve_http_requests_total` / latency histogram (path IDs collapsed)
- `autoresolve_diagnosis_runs_total` / duration
- `autoresolve_rag_retrievals_total` (`hit`/`miss`)
- `autoresolve_diagnosis_queue_depth`

Pipeline ops: freshness/quarantine/watermark SQL helpers in `autoresolve_dbx.ops.monitoring`.

### MLflow (Phase 18)

- Per-diagnosis run tags/params/metrics via `MlflowPort`
- Memory adapter for local/test; optional real `mlflow` extra
- Admin registry API: register → Staging → Production
- Diagnosis continues if tracking fails (`mlflow_run_id` may be null)

---

## 11. How we built it (phase-by-phase)

Implementation followed `.cursor/implementation-plan.md` **one phase at a time**.

| Phase | Delivered |
|---|---|
| 1–2 | Blueprint, ADRs, architecture, threat model, SLOs |
| 3 | Repo scaffolds (backend/frontend/databricks/infra/CI) |
| 4 | UC DDL, volumes, grants, warehouse helpers, jobs skeletons |
| 5–7 | Bronze → Silver → Gold packages, DDL, notebooks, tests |
| 8–10 | Knowledge, embeddings, Vector Search adapters/runbooks |
| 11–12 | RAG + LLM diagnosis services (Serving + heuristic) |
| 13–14 | FastAPI incidents/diagnosis; React console |
| 15–16 | JWT/RBAC; feedback API + Gold sync path |
| 17–18 | Metrics/logging; MLflow tracking + promote API |
| 19–20 | Docker Compose; GitHub Actions CI + Dependabot |
| 21 | Coverage gates, contracts, smoke, component tests |
| 22 | Deploy/migrate/rollback runbooks; gated CD image push |

Status: **all phases 1–22 COMPLETE** (offline-complete where cloud credentials were unavailable).

---

## 12. Local runtime & configuration

### Recommended: Compose

```bash
docker compose -f infra/compose/docker-compose.yml \
  --env-file infra/compose/.env.compose up --build
```

Services: `postgres`, `api` (`PERSISTENCE_BACKEND=sql`), `frontend` (nginx).

### Config sources

- Root `.env.example` — full knob catalog
- `infra/compose/.env.compose` — Compose defaults (offline-friendly)
- `docs/ops/environment-matrix.md` — env × backend × secrets matrix

### Backend console (non-Docker)

```bash
cd backend && python -m venv .venv && .\.venv\Scripts\activate
pip install -e ".[dev]"
autoresolve-api
```

### Frontend console

```bash
cd frontend && npm ci && npm run dev
```

---

## 13. Testing strategy

| Suite | Location | Purpose |
|---|---|---|
| Backend unit | `backend/tests/unit/` | API/services offline (memory/heuristic) |
| Backend integration | `backend/tests/integration/` | SQL via aiosqlite |
| Databricks unit | `databricks/tests/` | Transform/RAG/LLM helpers |
| Contracts | `tests/contracts/` | OpenAPI paths, diagnosis fields, doc↔code tables |
| Smoke | `tests/smoke/` + `infra/scripts/smoke-api.py` | Health → login → list incidents |
| Frontend | `frontend/src/**/*.test.*` | Utils + Login/RequireAuth/List/Diagnosis |

Coverage gates:

- Backend: `--cov-fail-under=70`
- Frontend: Vitest thresholds (lines/functions/statements ≥ 35%)

---

## 14. CI/CD

### CI (`.github/workflows/ci.yml`)

Jobs: backend (ruff/mypy/pytest+cov), frontend (lint/test:coverage/build), databricks tests, compose validate, docker image **build** (no push), advisory security, `ci-ok` gate.

### CD (`.github/workflows/cd.yml`)

`workflow_dispatch` with GitHub Environment:

| `ENABLE_CD` | Behavior |
|---|---|
| false / unset | No-op success |
| true | Registry login → push API/frontend tags → optional `DEPLOY_WEBHOOK_URL` |

Secrets: `REGISTRY_URL`, `REGISTRY_USERNAME`, `REGISTRY_PASSWORD`, optional webhook.

Dependabot: pip/npm/actions/docker.

---

## 15. Deployment & rollback

Hub: `docs/engineering/deployment-phase22.md`.

### Promotion

`local → dev → staging → prod` (config-only).

### Postgres migrations

Alembic revisions:

1. `001_diagnosis_requests`
2. `002_auth_tables`
3. `003_feedback`

Policy: forward-compatible where possible; prod prefers roll-forward over downgrade.

### Databricks apply order

1. UC catalog/schemas/volumes/grants  
2. Bronze/Silver/Gold/AI DDL  
3. Import jobs (paused)  
4. Vector Search / Serving / MLflow wiring  
5. Point API env at warehouse/catalog  
6. Unpause schedules after freshness checks  

### Rollback

- Prefer previous **image tags**
- DB: snapshot restore or forward fix (avoid destructive prod downgrade)
- Databricks: pause jobs; revert job/notebook revision; Serving version pin

Checklist helper: `python infra/scripts/deploy-checklist.py`.

---

## 16. Security model

- JWT + RBAC; least privilege on routes
- Secrets via env / secret manager (never git)
- Unity Catalog grants for lakehouse
- STRIDE threat model: `docs/security/threat-model.md`
- RAG safety: retrieved text is data, not instructions
- CD gated; prod Environment protection recommended

---

## 17. Degradation & offline-complete posture

Architecture requires partial service over total outage:

| Dependency down | Behavior |
|---|---|
| Vector Search | Diagnoses may fail RAG or use empty/fallback context; browse incidents still works |
| Model Serving | Heuristic backend or failed diagnosis with error code — API stays up |
| MLflow | Diagnosis succeeds; `mlflow_run_id` null |
| Databricks warehouse | Memory incident backend for local; ready probe can soft-skip or gate via `HEALTH_CHECK_DATABRICKS` |

**Offline-complete** means the repo ships runnable code/docs/tests without claiming live workspace/registry cutover succeeded.

---

## 18. Key references

| Topic | Path |
|---|---|
| Simple guide | `DICTIONARY.md` |
| Architecture | `.cursor/architecture.md` |
| Phase tracker | `.cursor/implementation-plan.md` |
| Product | `docs/Product_Blueprint.md` |
| ADRs | `docs/adr/` |
| Docker | `docs/engineering/docker-phase19.md` |
| CI | `docs/engineering/ci-phase20.md` |
| Testing | `docs/engineering/testing-phase21.md` |
| Deploy | `docs/engineering/deployment-phase22.md` |
| Migrations / rollback | `docs/engineering/migrations.md`, `rollback.md` |
| Env matrix | `docs/ops/environment-matrix.md` |
| Databricks runbooks | `docs/databricks/` |

---

## Closing summary

AutoResolve AI is a **split-brain lakehouse + OLTP** system:

- **Databricks** owns analytical telemetry and RAG corpora  
- **PostgreSQL + FastAPI + React** own interactive diagnosis workflows  
- **Ports/adapters** keep cloud dependencies swappable for local demos and CI  
- **Phased delivery (1–22)** produced an offline-complete platform with production deploy runbooks and gated CD  

Operational productionization = apply those runbooks with real secrets, workspace, registry, and Environment protections.
