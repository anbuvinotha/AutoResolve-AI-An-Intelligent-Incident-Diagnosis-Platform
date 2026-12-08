# Databricks Vector Search (Phase 10)

**Status:** COMPLETE (index config + sync/client offline; live SDK sync optional)

## Purpose

Sync `ai.embedding_documents` into a Databricks Vector Search Delta-sync index and provide filtered similarity search for RAG (Phase 11).

## Artifacts

| Artifact | Path |
|---|---|
| Sync watermark DDL | `databricks/sql/ai/002_vector_search_sync.sql` |
| Index definition | `databricks/vector_search/index_incident_knowledge_v1.json` |
| Package | `databricks/src/autoresolve_dbx/vector_search/` |
| Notebook | `databricks/notebooks/vector_sync.py` |
| API adapter | `backend/.../infrastructure/vector/retriever.py` |

## Index

- Endpoint: `autoresolve_{env}_vs_endpoint`
- Index: `autoresolve_{env}_incident_knowledge_{version}`
- Source: `autoresolve_{env}.ai.embedding_documents`
- PK: `doc_id` · embedding column: `embedding`

## Metadata filters

`service_id`, `environment`, `severity`, `approved`, `source_type`, `embedding_version`, `incident_id`

Default retrieval filter includes `approved=true` and `embedding_version=v1`.

## Operator bootstrap (workspace)

1. Apply `002_vector_search_sync.sql`.
2. Create Vector Search endpoint (console/SDK).
3. Create Delta-sync index from the JSON definition (match catalog/env).
4. Run `embed_corpus` then `vector_sync` with `dry_run=false` and `trigger_sync=true` when SDK creds exist.
5. Validate with a filtered similarity query.

Offline: `dry_run=true` records a skipped watermark and prints the sync plan.

## Clients

| Client | Use |
|---|---|
| `InMemoryVectorSearchClient` | Unit tests / local dry retrieval |
| `DatabricksVectorSearchClient` | Workspace SDK queries |
| `VectorSearchRetriever` | FastAPI `RetrieverPort` adapter |

## Next

Phase 11 — RAG retriever orchestration + prompt context packing.
