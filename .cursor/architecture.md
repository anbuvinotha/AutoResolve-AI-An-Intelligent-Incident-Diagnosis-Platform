# AutoResolve AI — System Architecture

**Status:** Phase 2 (Reviewed & Refined)  
**Owner:** Lead Enterprise Architect  
**Last Updated:** 2026-08-10  
**Review:** [`docs/engineering/architecture-review-phase2.md`](../docs/engineering/architecture-review-phase2.md)

This document is the authoritative architecture specification. Implementation MUST conform to it.

---

## 1. Product Context

AutoResolve AI diagnoses production incidents by correlating multi-source operational telemetry on Databricks, retrieving historically similar incidents via vector search, and producing evidence-backed LLM diagnoses exposed through authenticated REST APIs and a React operations dashboard.

Primary users: SRE / on-call engineers, platform engineers, incident commanders, and reliability leadership.

---

## 2. Architectural Style

| Concern | Style |
|---|---|
| Data platform | Medallion Lakehouse (Bronze / Silver / Gold) |
| Analytics compute | Databricks (Unity Catalog, Delta, DLT, Workflows, SQL Warehouse) |
| AI stack | Embeddings → Databricks Vector Search → RAG → Mosaic AI / Model Serving + MLflow |
| Application API | Clean Architecture + FastAPI |
| Persistence (app) | PostgreSQL via SQLAlchemy + Alembic |
| UI | React SPA (TypeScript, Tailwind, Shadcn, React Query) |
| Delivery | Docker / Compose + GitHub Actions |

Cross-cutting: configuration-driven development, structured logging, metrics/traces, retry policies, JWT security.

---

## 3. Logical Architecture

```
┌──────────────────────────────────────────────────────────────────────────┐
│                         React Dashboard (SPA)                            │
│              Incidents · Diagnosis · Feedback · Admin                    │
└────────────────────────────────┬─────────────────────────────────────────┘
                                 │ HTTPS / JWT
┌────────────────────────────────▼─────────────────────────────────────────┐
│                         FastAPI Application                              │
│  Auth · Incidents · Diagnosis · Feedback · Health · Admin                │
│  Domain Services · Repositories · Adapters (Databricks / Vector / LLM)   │
└───────┬───────────────────────────────┬──────────────────────────────────┘
        │                               │
        ▼                               ▼
┌───────────────────┐         ┌─────────────────────────────────────────────┐
│   PostgreSQL      │         │           Databricks Lakehouse              │
│ Users / Sessions  │         │ Unity Catalog catalogs & schemas            │
│ Feedback / Audit  │         │ Bronze → Silver → Gold Delta tables         │
│ App config meta   │         │ Embeddings · Vector Search · RAG · Serving  │
└───────────────────┘         │ MLflow · Workflows · SQL Warehouse          │
                              └─────────────────────────────────────────────┘
```

---

## 4. Medallion Data Architecture

### 4.0 Unity Catalog Naming

| Level | Pattern | Example |
|---|---|---|
| Catalog | `autoresolve_{env}` | `autoresolve_dev` |
| Schema | `bronze` \| `silver` \| `gold` \| `ai` \| `ops` | `autoresolve_dev.gold` |
| Table | stable snake_case entity name | `incident_summary` |

`ai` schema holds embedding source tables and sync metadata. `ops` holds pipeline control/quarantine operational views where useful.

Landing paths use UC Volumes (preferred) or external locations documented per environment.

Phase 4 volumes (per catalog):

| Volume | Purpose |
|---|---|
| `bronze.landing` | Auto Loader source root (`logs|metrics|alerts|deployments`) |
| `bronze.quarantine` | Unreadable / rejected files |
| `ops.artifacts` | Pipeline operational artifacts |

Runbooks: `docs/databricks/`. DDL: `databricks/sql/uc/`.

### 4.1 Bronze — Raw Ingest

Immutable landing zone for source telemetry. Prefer append-only Delta tables with ingestion metadata.

| Domain | Examples | Ingest Pattern |
|---|---|---|
| Logs | Application, platform, job logs | Auto Loader (cloud files) / structured streaming |
| Metrics | Latency, error rate, saturation | Auto Loader / batch connectors |
| Alerts | PagerDuty / monitoring webhooks / alert exports | Auto Loader / API → landing |
| Deployment Events | CI/CD deploys, config changes, releases | Event export → Auto Loader |

Bronze requirements:

- Preserve raw payload (`raw_payload` VARIANT/STRING JSON).
- Stamp `_ingested_at`, `_source_system`, `_source_file`, `_batch_id`.
- No business transformation beyond schema inference / quarantine of unreadable files.
- Unity Catalog volume or external location for landing paths.

### 4.2 Silver — Cleaned & Correlated

Curated operational entities ready for analytical join and incident correlation.

Transformations:

- Cleaning (null handling, type coercion, deduplication)
- Validation (schema contracts, referential checks, quarantine tables)
- Normalization (canonical service names, severity enums, UTC timestamps)
- Correlation (join logs/metrics/alerts/deploys by `service_id`, `environment`, time windows, `trace_id` / `correlation_id`)

Silver outputs (logical entities):

- `silver.normalized_logs`
- `silver.normalized_metrics`
- `silver.normalized_alerts`
- `silver.deployment_events`
- `silver.correlated_signals`
- `silver.data_quality_quarantine`

Prefer Delta Live Tables (DLT) for declarative pipelines with expectations; Databricks Workflows for orchestration where DLT is not appropriate.

### 4.3 Gold — Business & AI Serving Marts

| Table / Entity | Purpose |
|---|---|
| `gold.incident_summary` | Canonical incident rollups for UI and APIs |
| `gold.historical_rca` | Structured root-cause analyses from past incidents |
| `gold.knowledge_base` | Curated remediation playbooks and tribal knowledge |
| `gold.engineer_feedback` | Human ratings / corrections on AI diagnoses (also synced from app DB) |

Gold is the exclusive upstream for embeddings and RAG retrieval corpora.

### 4.4 Incident Formation (Correlation Rules)

Incidents are analytical entities produced in Gold from Silver correlated signals.

Baseline rules (configurable; defaults below):

1. **Primary anchor:** alert events (severity ≥ configured threshold) or explicit incident imports.
2. **Correlation keys:** `service_id` + `environment` (+ optional `trace_id` / `correlation_id` when present).
3. **Time window:** default ±15 minutes around anchor (config: `INCIDENT_CORRELATION_WINDOW_MINUTES`).
4. **Associated signals:** normalized logs, metrics anomalies, and deployment events in-window for the same keys.
5. **Identity:** stable `incident_id` (UUID) assigned at first Gold materialization; updates are upserts on the same id while open.
6. **Status:** `open` → `mitigating` → `resolved` (mapped from alert lifecycle / operator fields when available).

Detailed column contracts land with Phases 6–7; rules above are binding for design.

---

## 5. AI / RAG Architecture

```
Gold corpora
    → Embedding jobs (Mosaic AI / approved embedding endpoint)
    → Delta tables with vector columns / sync source (schema `ai`)
    → Databricks Vector Search index
    → RAG (`rag-v1`): query + filters → fetch_k → re-rank/diversify → pack budget
    → Prompt assembly (`prompt_payload` + citations / snippet hashes)
    → LLM diagnosis via Model Serving (`diagnosis-prompt-v1`, structured JSON)
    → Parse / validate / confidence floor / evidence merge
    → Structured diagnosis response (Pydantic contract in Phase 13 API)
    → Persist diagnosis_request/result in PostgreSQL (API SoR)
    → Record MLflow run metadata
    → Promote accepted/curated RCA into Gold (governed job)
```

Sequences: `docs/engineering/sequence-diagrams.md`. Lineage: `docs/engineering/data-lineage.md`.

### 5.1 Diagnosis Contract (logical)

Every diagnosis MUST include:

- `incident_id`
- `diagnosis_id`
- `status` (`queued` \| `running` \| `succeeded` \| `failed`)
- `root_cause_hypothesis` (when succeeded)
- `confidence` (0–1)
- `evidence[]` (source refs: table, row keys, timestamps, snippet hashes)
- `similar_incidents[]`
- `recommended_actions[]`
- `model_version` / `prompt_version` / `retriever_version`
- `mlflow_run_id` (nullable if tracking unavailable)
- `error_code` / `error_message` (when failed)
- `generated_at` / `completed_at`

### 5.2 Safety & Governance

- Prompt injection defenses on retrieved and user-supplied text.
- PII redaction policies before embedding and prompting where required.
- Model and prompt versions tracked in MLflow.
- Human feedback loop updates Gold knowledge and evaluation datasets.
- Diagnosis execution is **asynchronous** by default (ADR-006).

---

## 6. Application Architecture (Backend)

Layering (dependency rule: inward only):

```
api/            → HTTP adapters (FastAPI routers, deps)
application/    → use cases / services (including diagnosis orchestration)
domain/         → entities, value objects, ports (interfaces)
infrastructure/ → SQLAlchemy repos, Databricks clients, vector/LLM adapters, workers
core/           → config, logging, security, errors, middleware
```

Patterns:

- Repository Pattern for PostgreSQL aggregates.
- Ports & Adapters for Databricks SQL Warehouse, Vector Search, Model Serving, MLflow.
- Dependency Injection via FastAPI `Depends` and composition roots.
- Pydantic schemas at API boundaries; domain models inside.

### 6.1 Port Catalog (Domain Ports)

| Port | Responsibility |
|---|---|
| `IncidentReadPort` | Read incident summaries/details (Warehouse/Gold) |
| `DiagnosisRepository` | Persist/load diagnosis requests & results (Postgres) |
| `RetrieverPort` | Vector Search similarity queries |
| `LlmDiagnosisPort` | Model Serving structured generation |
| `FeedbackRepository` | Feedback CRUD (Postgres) |
| `UserRepository` | Users/roles (Postgres) |
| `AuditPort` | Authz-sensitive audit events |
| `MlflowPort` | Start/log/end runs for diagnosis |
| `ClockPort` / `IdGeneratorPort` | Testable time and IDs |

PostgreSQL owns:

- Users, roles, refresh/session metadata
- Feedback submissions (SoR before lake sync)
- Audit events for authz-sensitive actions
- **Diagnosis requests and results (API SoR — ADR-005)**

Databricks owns analytical truth for incidents and retrieval corpora. The API reads Gold / Vector Search via warehouse or SDK; it does not mutate Bronze/Silver directly from user traffic. Gold RCA promotion is job-mediated.

---

## 7. Frontend Architecture

- React + TypeScript SPA
- Tailwind CSS + Shadcn UI component system
- React Query for server state (incidents, diagnoses, feedback)
- Diagnosis UX: POST then poll/refetch by `diagnosis_id` until terminal status (ADR-006)
- Route-level auth guards using JWT access tokens
- Feature modules: Auth, Incidents, Diagnosis Detail, Feedback, Admin/Health

UI principles for this product surface (operations console): clarity, density appropriate for SRE workflows, accessible contrast, no decorative clutter that obscures incident signal.

---

## 8. Security Architecture

| Layer | Controls |
|---|---|
| Identity | JWT access tokens; password hashing (argon2/bcrypt); role claims |
| API | AuthN middleware, RBAC on routes, rate limiting, CORS allowlists |
| Input | Pydantic validation; max payload sizes; SQL parameterization |
| Secrets | Env / secret manager; never in git |
| Databricks | Unity Catalog grants; service principals; least-privilege warehouse |
| Data | Classification tags; PII handling policy; audit logs |
| Supply chain | Locked deps; CI vulnerability scans |

Roles (baseline): `viewer`, `engineer`, `admin`.

---

## 9. Observability

- Structured JSON logs with `correlation_id` / `request_id`
- Metrics: request latency, error rate, diagnosis latency, retrieval hit rate
- Health endpoints: liveness, readiness (DB + optional Databricks ping)
- Pipeline observability: DLT expectations, Workflow run status, quarantine volumes
- MLflow for model/prompt/experiment tracking

---

## 10. Deployment Architecture

```
GitHub Actions → build/test/lint → container images → deploy env
Docker Compose (local/dev): api + postgres + (optional) frontend
Databricks Workspace: Unity Catalog objects, DLT/Workflows, Vector Search, Serving
```

Environments: `local`, `dev`, `staging`, `prod` with environment-specific config only (no code forks).

---

## 11. Repository Layout (Target)

```
.
├── .cursor/                  # Immutable agent/project instructions
├── docs/                     # Product & engineering documentation
├── backend/                  # FastAPI application (src/autoresolve/*)
├── frontend/                 # React TypeScript SPA
├── databricks/               # SQL, pipelines, jobs, autoresolve_dbx package
├── infra/                    # Docker, compose, scripts (Phase 19+)
├── .github/workflows/        # CI/CD
├── tests/                    # Cross-cutting e2e / contracts
├── .env.example
└── README.md
```

Backend package layout (Clean Architecture):

```
backend/src/autoresolve/
  api/ application/ domain/ infrastructure/ core/
```

Exact internals continue to be refined by later phases. This target layout MUST be respected unless architecture is formally revised.

---

## 12. Non-Functional Requirements

| NFR | Target Guidance |
|---|---|
| Availability | API designed for multi-instance; DB migrations backward-compatible; API availability SLO 99.5% |
| Latency | Budgets in `docs/engineering/sla-slo.md`; diagnosis async (accept ≤ 300 ms p95; result ≤ 45 s p95) |
| Scalability | Lakehouse scales independently of API replicas; diagnosis worker concurrency configurable |
| Maintainability | Typed boundaries, ADR for major changes, module docs |
| Testability | Domain logic unit-tested without Databricks; adapters integration-tested |
| Recoverability | Idempotent pipelines; quarantine; replay from Bronze |
| Freshness | Gold lag ≤ 15 min p95; vector index lag ≤ 60 min p95 (prod) |

---

## 13. Architecture Decision Records

ADRs live under `docs/adr/`. Decisions:

- ADR-001: Medallion on Databricks as analytical backbone
- ADR-002: PostgreSQL for transactional application state
- ADR-003: RAG via Databricks Vector Search + Model Serving
- ADR-004: Clean Architecture for FastAPI backend
- ADR-005: Diagnosis persistence split (Postgres API SoR + Gold analytics)
- ADR-006: Asynchronous diagnosis API (202 + poll)

---

## 14. Change Control

Any change that alters layer boundaries, systems of record, auth model, or medallion contracts requires:

1. Update to this file
2. ADR (if decision-level)
3. Implementation plan status note
4. Downstream doc updates (API, data contracts)

---

## 15. Runtime Sequences (Summary)

Authoritative diagrams: `docs/engineering/sequence-diagrams.md`.

1. **Diagnose:** UI POST → API enqueues Postgres request → 202 → worker loads Gold context → Vector Search → LLM → persist result → UI polls.
2. **Feedback:** UI POST → Postgres SoR → scheduled sync → `gold.engineer_feedback` → optional curated knowledge update.
3. **Ingest:** Landing → Auto Loader Bronze → DLT Silver → Gold → embeddings → Vector Search sync.

---

## 16. Data Lineage (Summary)

Authoritative lineage: `docs/engineering/data-lineage.md`.

Bronze is the replay root. Silver quarantines contract failures. Gold serves API reads and AI corpora. Postgres serves auth, feedback, and diagnosis API state. MLflow serves experiment metadata.

---

## 17. Closed-Loop Learning

```
Diagnosis (Postgres) → Engineer Feedback (Postgres)
        → sync job → gold.engineer_feedback
        → quality metrics / eval datasets (MLflow)
        → approval-gated updates to gold.knowledge_base / historical_rca
        → re-embed + Vector Search sync
```

v1 does **not** auto-apply unreviewed feedback into the knowledge corpus.

---

## 18. Failure & Degradation Modes

| Dependency down | User-visible behavior | System behavior |
|---|---|---|
| PostgreSQL | API unavailable (except maybe static UI shell) | Fail ready check |
| SQL Warehouse / Gold read | Incident list/detail degraded/error | Return structured errors; no silent empty success |
| Vector Search | Diagnosis fails with `retriever_unavailable` | Mark diagnosis failed; incidents still browsable |
| Model Serving | Diagnosis fails with `llm_unavailable` | Same as above |
| MLflow | Diagnosis may still succeed | Log warning; `mlflow_run_id` null |
| Embedding/sync lag | Diagnoses use stale corpus | Expose corpus watermark in ops metrics; UI may show data-as-of when available |

Prefer **browse incidents without new diagnoses** over full outage when AI dependencies fail.

