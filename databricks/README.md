# Databricks

Lakehouse assets for AutoResolve AI: Unity Catalog DDL, Bronze Auto Loader, jobs, and notebooks.

**Implementation status:** Phase 10 Vector Search complete. Next: Phase 11 RAG.

## Layout

```
sql/.../ai/                    # embedding + vector sync DDL
vector_search/*.json           # index definitions
src/autoresolve_dbx/vector_search/
notebooks/vector_sync.py
```

## Docs

- [`docs/databricks/vector-search.md`](../docs/databricks/vector-search.md)
- [`docs/data-contracts/embeddings.md`](../docs/data-contracts/embeddings.md)
