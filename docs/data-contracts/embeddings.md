# Embeddings Data Contracts

**Phase:** 9  
**Catalog pattern:** `autoresolve_{env}.ai.*`

## Tables

### `embedding_documents`

| Column | Type | Description |
|---|---|---|
| `doc_id` | STRING | Stable id: hash(source_type, source_id, chunk_index, embedding_version) |
| `source_type` | STRING | `knowledge_base` \| `historical_rca` |
| `source_id` | STRING | Upstream article/rca id |
| `chunk_index` | INT | Zero-based chunk index |
| `text` | STRING | Chunk text embedded |
| `content_hash` | STRING | SHA-256 of chunk text |
| `embedding` | ARRAY\<FLOAT\> | Dense vector |
| `embedding_model` | STRING | Model endpoint / name |
| `embedding_version` | STRING | Version label (bump to force re-embed) |
| `embedding_dim` | INT | Vector dimensionality |
| `service_id` / `environment` / `severity` | STRING | Filter metadata |
| `approved` | BOOLEAN | Prefer true for retrieval (KB) |
| `incident_id` | STRING | Optional |
| `metadata` | STRING | JSON extras |
| `source_updated_at` | TIMESTAMP | Upstream updated_at |
| `embedded_at` | TIMESTAMP | Embed time |
| `_batch_id` | STRING | Job batch |

### `embedding_job_watermark`

Tracks last successful incremental run per `(job_name, embedding_version)`.

## Corpus selection (v1)

| Source | Include when |
|---|---|
| `gold.knowledge_base` | `approved = true` |
| `gold.historical_rca` | `source IN ('engineer','promoted_diagnosis')` OR (`source='system_draft'` AND `confidence >= 0.7` AND `status='resolved'`) |

## Incremental strategy

1. Read watermark for `(embed_gold_corpus, embedding_version)`.
2. Select upstream rows with `updated_at > last_source_updated_at` (or all on first run / version bump).
3. Chunk → hash → skip chunks whose `(doc_id, content_hash, embedding_version)` already match.
4. Embed new/changed chunks; merge/append into `embedding_documents`.
5. Advance watermark.

## Versioning

- `embedding_model` + `embedding_version` are required on every row.
- Changing `embedding_version` triggers full re-embed for that version namespace (previous version rows retained until purged by ops).

## Default model config

Configured via env / job widgets (no secrets in git):

- `EMBEDDING_MODEL` (default `databricks-gte-large-en` or org-approved endpoint)
- `EMBEDDING_VERSION` (default `v1`)
- `EMBEDDING_DIM` (default `1024` for gte-large-class models; override to match endpoint)
