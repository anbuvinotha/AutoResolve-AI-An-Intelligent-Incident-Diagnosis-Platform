# LLM Diagnosis (Phase 12)

**Status:** COMPLETE

## Purpose

Produce evidence-backed structured diagnoses from RAG `prompt_payload` via Databricks Model Serving (or an offline heuristic for local/dev).

## Flow

```
RagService.build_context
    → prompt_payload (incident + retrieved_context + citations)
    → LlmDiagnosisPort.generate (Model Serving | heuristic)
    → parse/validate JSON draft
    → merge RAG citations into evidence[]
    → confidence floor by evidence count
    → diagnosis contract (succeeded | failed)
```

## Artifacts

| Artifact | Path |
|---|---|
| Prompt / parse / assemble | `databricks/src/autoresolve_dbx/llm/` |
| Application service | `backend/src/autoresolve/application/services/diagnosis.py` |
| Serving + heuristic clients | `backend/src/autoresolve/infrastructure/llm/` |
| Domain input | `backend/src/autoresolve/domain/entities/diagnosis.py` |

## Versions

- `prompt_version = diagnosis-prompt-v1`
- Default offline `model_version = offline-heuristic-v1`
- Configure serving via `LLM_BACKEND` / `LLM_ENDPOINT_URL` / `LLM_MODEL_VERSION`

## Failure modes

| `error_code` | When |
|---|---|
| `retriever_unavailable` | Vector Search / RAG failure |
| `rag_invalid_context` | Missing `prompt_payload` |
| `llm_unavailable` | Serving HTTP/network failure |
| `llm_invalid_output` | JSON/schema parse failure |

## Success contract (summary)

Matches architecture §5.1: `incident_id`, `diagnosis_id`, `status`, hypothesis, confidence, evidence, similar_incidents, recommended_actions, `model_version` / `prompt_version` / `retriever_version`, optional `mlflow_run_id`.

## Out of scope (later phases)

- HTTP `202` enqueue + poll routes → Phase 13 (**COMPLETE**)
- Postgres persistence of diagnosis rows → Phase 13 (**COMPLETE**)
- Full MLflow experiment tracking → Phase 18 (**COMPLETE** — `mlflow-phase18.md`)

## Next

Phase 14 — React Dashboard.
