# Threat Model (STRIDE)

**Status:** Phase 2  
**Related:** `docs/security/overview.md`, `.cursor/architecture.md` §8

## In-Scope Assets

- User credentials and JWT material
- Incident telemetry and RCA text (may include sensitive operational data)
- LLM prompts/outputs and Vector Search corpus
- Unity Catalog data products
- CI/CD and deployment credentials

## Trust Boundaries

1. Browser ↔ FastAPI  
2. FastAPI ↔ PostgreSQL  
3. FastAPI ↔ Databricks (Warehouse / Vector Search / Model Serving / MLflow)  
4. Landing zone ↔ Bronze ingest  
5. Operator ↔ Databricks workspace console  

## STRIDE Analysis

### Spoofing

| Threat | Impact | Mitigation |
|---|---|---|
| Stolen JWT used as engineer | Unauthorized diagnosis/feedback | Short access TTL; refresh rotation; HTTPS only; logout/revoke list (Phase 15) |
| Forged service principal use | Pipeline/data abuse | Workspace secret scopes; SP least privilege; no long-lived PATs in prod jobs |
| Fake alert files in landing | Poisoned incidents | Controlled landing ACLs; Bronze source allowlists; Silver validation |

### Tampering

| Threat | Impact | Mitigation |
|---|---|---|
| Mutating Gold via API | Corrupt analytical truth | API never writes Bronze/Silver; Gold writes only via governed jobs |
| Prompt/result tampering in transit | Bad diagnoses | TLS; integrity via persisted hashes of evidence snippets |
| Dependency confusion / poisoned packages | RCE | Locked manifests; CI vulnerability scans; private index policy if required |

### Repudiation

| Threat | Impact | Mitigation |
|---|---|---|
| Denied feedback/admin actions | Audit gaps | Append-only audit events in PostgreSQL for authz-sensitive actions |
| Denied diagnosis trigger | Support disputes | diagnosis_request ledger with actor_id + timestamps |

### Information Disclosure

| Threat | Impact | Mitigation |
|---|---|---|
| LLM echoes secrets from logs | Secret leakage to UI | PII/secret redaction before embed/prompt; output filtering hooks |
| Over-broad Vector Search hits | Cross-service data bleed | Metadata filters (service/env); UC grants; query scoped to authorized context |
| Verbose 500s to clients | Stack/internal leak | Stable error envelope; detail only in logs |
| Log sinks contain tokens | Credential leak | Structured log redaction middleware |

### Denial of Service

| Threat | Impact | Mitigation |
|---|---|---|
| Diagnosis spam | Model Serving cost/latency blowup | Per-user/per-incident rate limits; max workers; queue backpressure |
| Large payload posts | API exhaustion | Body size limits; Pydantic constraints |
| Pipeline flood | Cluster cost | Auto Loader maxFiles/maxBytes controls; quota alerts |

### Elevation of Privilege

| Threat | Impact | Mitigation |
|---|---|---|
| viewer triggers diagnosis | Unauthorized spend/actions | RBAC on routes (`engineer+`) |
| engineer provisions users | Account takeover path | admin-only user APIs |
| Job SP with wide UC grants | Lateral data access | Schema-scoped grants; separate SP per domain where practical |
| Stolen CD registry / webhook secrets | Unauthorized image push or host roll | GitHub Environment secrets; `ENABLE_CD` gate; prod required reviewers; short-lived tokens ([deployment-phase22.md](../engineering/deployment-phase22.md)) |
| Accidental prod deploy from CD | Outage / bad release | Environment protection; concurrency group; documented rollback |

## AI-Specific Abuse Cases

| Abuse | Mitigation |
|---|---|
| Prompt injection via malicious log lines | Treat retrieved text as untrusted data; system instructions separated; structured output schema enforcement |
| Data exfiltration via crafted incident context | Scope retrieval filters; do not tool-call arbitrary network from diagnosis path in v1 |
| Model hallucination presented as fact | Evidence citations required; confidence field; engineer feedback loop |

## Residual Risk

- Insider threats with Databricks admin rights require org IAM controls outside this app.
- Upstream observability vendors remain outside AutoResolve trust boundary; landing ACLs are the control point.

## Review Cadence

Revisit at major auth, feedback, and deployment changes. Phase 22 deployment/CD threats documented above (2026-08-10).
