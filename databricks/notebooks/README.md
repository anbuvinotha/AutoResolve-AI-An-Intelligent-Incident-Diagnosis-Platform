# Thin notebook entrypoints

| Notebook | Path in workspace (suggested) | Phase |
|---|---|---|
| Bronze ingest | `/Repos/autoresolve/notebooks/bronze_ingest` | 5 |
| Silver transform | `/Repos/autoresolve/notebooks/silver_transform` | 6 |
| Gold publish | `/Repos/autoresolve/notebooks/gold_publish` | 7 |
| Knowledge ingest | `/Repos/autoresolve/notebooks/knowledge_ingest` | 8 |
| Embed corpus | `/Repos/autoresolve/notebooks/embed_corpus` | 9 |
| Vector sync | `/Repos/autoresolve/notebooks/vector_sync` | 10 |

Repo sources:

- `databricks/notebooks/bronze_ingest.py`
- `databricks/notebooks/silver_transform.py`
- `databricks/notebooks/gold_publish.py`
- `databricks/notebooks/knowledge_ingest.py`
- `databricks/notebooks/embed_corpus.py`
- `databricks/notebooks/vector_sync.py`

Notebooks must remain thin: call into `autoresolve_dbx` rather than embedding business logic.
