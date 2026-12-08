# Embeddings (Phase 9)

**Status:** COMPLETE (schema + job offline; Mosaic HTTP embedder optional)

## Purpose

Chunk Gold knowledge/RCA corpora, generate versioned embeddings, and store them in `ai.embedding_documents` with incremental watermarks for Vector Search (Phase 10).

## Artifacts

| Artifact | Path |
|---|---|
| DDL | `databricks/sql/ai/001_embedding_tables.sql` |
| Contracts | `docs/data-contracts/embeddings.md` |
| Package | `databricks/src/autoresolve_dbx/embeddings/` |
| Notebook | `databricks/notebooks/embed_corpus.py` |

## Backends

| Backend | When |
|---|---|
| `HashEmbedder` | Default offline / unit tests / dry-run |
| `MosaicAIEmbedder` | `EMBEDDING_BACKEND=mosaic` or `prefer_http_embedder=true` with Databricks creds |

## Incremental strategy

Watermark per `(job_name, embedding_version)` + content-hash skip for unchanged chunks. Bump `embedding_version` to force a new version namespace.

## Workspace run

1. Apply AI DDL.
2. Ensure approved KB / curated RCA exist.
3. Run `embed_corpus` (hash backend first; switch to Mosaic when endpoint ready).
4. Validate row counts and embedding_dim.

## Next

Phase 10 — Databricks Vector Search index sync from `ai.embedding_documents`.
