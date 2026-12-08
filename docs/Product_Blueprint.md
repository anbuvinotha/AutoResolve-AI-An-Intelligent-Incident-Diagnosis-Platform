# AutoResolve AI — Product Blueprint

**Document type:** Authoritative product specification  
**Version:** 1.0.0  
**Date:** 2026-08-10  
**Status:** Baseline  

> This Markdown document is the authoritative Product Blueprint for AutoResolve AI.  
> If a PDF export exists (`Product_Blueprint.pdf`), it MUST be generated from this source and MUST NOT diverge.

---

## 1. Executive Summary

AutoResolve AI is an enterprise AIOps platform that shortens mean time to diagnose (MTTD) for production incidents. It ingests operational telemetry into a Databricks Lakehouse (Medallion Architecture), builds a historical knowledge corpus, retrieves similar past incidents with Databricks Vector Search, and generates evidence-backed root-cause hypotheses using Mosaic AI / Model Serving. Diagnoses are delivered through a secured FastAPI backend and a React operations dashboard. Engineers can rate and correct AI output, continuously improving the knowledge base.

---

## 2. Problem Statement

Modern on-call teams drown in disconnected signals: logs, metrics, alerts, and deployment events live in separate systems. Historical tribal knowledge is tribal. Manual correlation is slow and inconsistent. Existing chat-with-logs tools often lack governed data pipelines, provenance, and enterprise controls.

AutoResolve AI solves this by:

1. Centralizing telemetry on a governed Lakehouse.
2. Correlating signals into incident-centric gold datasets.
3. Retrieving similar historical RCAs and playbooks via vector search.
4. Producing structured, citeable LLM diagnoses.
5. Closing the loop with engineer feedback.

---

## 3. Goals & Non-Goals

### 3.1 Goals

- Reduce time from alert to credible root-cause hypothesis.
- Provide evidence citations tied to lakehouse data and historical RCAs.
- Maintain enterprise governance (Unity Catalog, JWT RBAC, auditability).
- Make the system deployable via Docker and operable via CI/CD.
- Continuously learn from engineer feedback.

### 3.2 Non-Goals (v1)

- Fully autonomous production remediations / auto-remediation execution.
- Replacing existing observability vendors as a primary metrics store.
- Multi-tenant SaaS billing (single-enterprise deployment model for v1).
- Real-time chat replacement for all SRE tooling.

---

## 4. Personas & Primary Use Cases

| Persona | Needs |
|---|---|
| On-call Engineer | Fast diagnosis, evidence, similar incidents, clear actions |
| Incident Commander | Incident summary, blast radius context, status |
| Platform Engineer | Pipeline health, data quality, deployment of models/indexes |
| Admin | Users/roles, configuration, audit |
| Reliability Lead | Trends, feedback quality, model performance via MLflow |

### Core Use Cases

1. **Ingest & correlate** multi-source telemetry into incident summaries.
2. **View incidents** in the dashboard with severity, services, timeline.
3. **Request AI diagnosis** for an incident; receive structured RCA hypothesis.
4. **Inspect evidence** and similar historical incidents.
5. **Submit feedback** (agree/disagree, corrected root cause, notes).
6. **Administer** access and monitor system health.

---

## 5. Product Capabilities (v1 Scope)

| Capability | Description | Priority |
|---|---|---|
| Bronze ingest | Logs, metrics, alerts, deployment events | P0 |
| Silver correlation | Clean, validate, normalize, correlate | P0 |
| Gold marts | Incident summary, historical RCA, knowledge base, feedback | P0 |
| Embeddings + Vector Search | Semantic retrieval over Gold corpora | P0 |
| RAG + LLM diagnosis | Structured diagnosis with provenance | P0 |
| REST API | Incidents, diagnosis, feedback, health | P0 |
| React dashboard | Incident ops console | P0 |
| JWT authentication & RBAC | viewer / engineer / admin | P0 |
| Feedback loop | Persist + influence knowledge | P0 |
| Monitoring & MLflow | Ops + model governance | P1 |
| Docker + CI/CD + deployment runbooks | Production delivery | P0 |

---

## 6. Functional Requirements

### 6.1 Data Platform

- FR-D1: System SHALL ingest raw logs, metrics, alerts, and deployment events into Bronze Delta tables with lineage metadata.
- FR-D2: System SHALL transform Bronze into validated Silver entities with quarantine for contract failures.
- FR-D3: System SHALL publish Gold `incident_summary`, `historical_rca`, `knowledge_base`, and feedback-derived datasets.
- FR-D4: Pipelines SHALL be idempotent and restart-safe.
- FR-D5: Unity Catalog SHALL govern access to all lakehouse objects.

### 6.2 AI Diagnosis

- FR-A1: System SHALL embed Gold knowledge/RCA corpora and sync to Databricks Vector Search.
- FR-A2: Given an incident context, System SHALL retrieve top-k relevant documents with metadata filters.
- FR-A3: System SHALL call a Model Serving endpoint to produce a structured diagnosis.
- FR-A4: Diagnosis SHALL include hypothesis, confidence, evidence, similar incidents, recommended actions, and version metadata.
- FR-A5: Prompt/model versions SHALL be trackable in MLflow.

### 6.3 Application

- FR-B1: FastAPI SHALL expose versioned REST APIs under `/api/v1`.
- FR-B2: PostgreSQL SHALL store users, auth artifacts, feedback, and audit records as defined in architecture.
- FR-B3: React dashboard SHALL allow authenticated users to browse incidents, view diagnoses, and submit feedback.
- FR-B4: JWT authentication SHALL protect non-public endpoints.
- FR-B5: RBAC SHALL enforce viewer/engineer/admin capabilities.

### 6.4 Operability

- FR-O1: Health endpoints SHALL report process and dependency readiness.
- FR-O2: Structured logs SHALL include request/correlation IDs.
- FR-O3: Docker Compose SHALL run API + PostgreSQL (+ frontend) for local development.
- FR-O4: GitHub Actions SHALL run lint/tests on changes.

---

## 7. Non-Functional Requirements

| ID | Category | Requirement |
|---|---|---|
| NFR-1 | Security | Secrets externalized; JWT; least privilege; input validation |
| NFR-2 | Reliability | Idempotent pipelines; bounded retries; quarantine |
| NFR-3 | Performance | Diagnosis and API latency budgets documented per environment |
| NFR-4 | Maintainability | Clean Architecture; tests; docs per module |
| NFR-5 | Observability | Logs/metrics; MLflow; pipeline expectation metrics |
| NFR-6 | Compliance readiness | Audit trail for authz-sensitive actions; PII policy hooks |

---

## 8. Technology Stack (Locked)

**Databricks:** Unity Catalog, Delta Lake, Delta Live Tables, Auto Loader, Workflows, PySpark, SQL Warehouse, MLflow, Vector Search, Mosaic AI, Model Serving  

**Backend:** Python, FastAPI, SQLAlchemy, Alembic, Pydantic, JWT  

**Frontend:** React, TypeScript, Tailwind CSS, Shadcn UI, React Query  

**Database:** PostgreSQL  

**Infrastructure:** Docker, Docker Compose, GitHub Actions  

---

## 9. Information Architecture (Product Objects)

- **Incident** — correlated operational event cluster with severity, services, window, status.
- **Signal** — normalized log/metric/alert/deploy event contributing to an incident.
- **Diagnosis** — AI-produced RCA artifact with evidence and versions.
- **Knowledge Article** — curated remediation / playbook content.
- **Historical RCA** — past confirmed or accepted root-cause record.
- **Feedback** — engineer evaluation of a diagnosis.
- **User** — authenticated principal with role.

---

## 10. User Journeys (Happy Paths)

### 10.1 Diagnose Incident

1. Engineer authenticates.
2. Opens Incidents list; selects an open incident.
3. Clicks **Run Diagnosis**.
4. API assembles incident context from Gold, retrieves similar knowledge, calls LLM.
5. UI renders hypothesis, confidence, evidence, similar incidents, actions.
6. Engineer submits feedback.

### 10.2 Pipeline Operator

1. Telemetry lands in cloud storage / landing zone.
2. Auto Loader writes Bronze.
3. DLT/Workflows promote Silver → Gold.
4. Embedding job updates vectors; Vector Search syncs.
5. Operator monitors expectations and quarantines.

---

## 11. Success Metrics

| Metric | Intent |
|---|---|
| Time-to-first-diagnosis | Speed of AI assist after incident creation |
| Diagnosis acceptance rate | Feedback “agree” / useful ratio |
| Evidence citation rate | Diagnoses with valid provenance |
| Pipeline freshness | Gold lag vs Bronze ingest |
| API error rate | Reliability of app tier |
| Retrieval precision@k (offline eval) | RAG quality |

---

## 12. Risks & Mitigations

| Risk | Mitigation |
|---|---|
| LLM hallucination | Mandatory evidence citations; confidence; feedback loop |
| Data contract drift | Quarantine + expectations + contract docs |
| Secret leakage | `.env.example` only; CI secret scanning discipline |
| Cost overrun (LLM/vector) | Routing thresholds; caching; batch embeddings |
| Over-coupling to one model | Versioned prompts; MLflow model registry abstraction |

---

## 13. Delivery Strategy

Implement in 22 phases per `.cursor/implementation-plan.md`. Do not ship the entire system in one unstructured generation. Each phase must meet Definition of Done in `.cursor/coding-standards.md` and the phase checklist in `.cursor/rules.md`.

---

## 14. Acceptance Criteria (Product v1)

Product v1 is accepted when:

1. Medallion pipelines produce Gold incident and knowledge datasets from sample/prod-like feeds.
2. Vector Search retrieval returns relevant historical context for sample incidents.
3. LLM diagnosis API returns the structured contract with provenance fields.
4. Dashboard supports login, incident browse, diagnosis view, feedback submit.
5. Docker Compose brings up app stack locally.
6. CI runs lint and tests successfully.
7. Documentation set is complete and consistent with running software.

---

## 15. Document Control

| Version | Date | Change |
|---|---|---|
| 1.0.0 | 2026-08-10 | Initial authoritative blueprint (Phase 1) |
