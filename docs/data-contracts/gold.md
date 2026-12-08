# Gold Data Contracts

**Phase:** 7  
**Catalog pattern:** `autoresolve_{env}.gold.*`

## Tables

| Table | Phase ownership | Description |
|---|---|---|
| `incident_summary` | 7 | Canonical incidents for API/UI |
| `historical_rca` | 7 | Draft/historical RCA serving records |
| `knowledge_base` | 8 | Curated playbooks / tribal knowledge |
| `engineer_feedback` | 16 sync (DDL shell in 7) | Feedback mart from PostgreSQL |

## `incident_summary`

| Column | Type | Description |
|---|---|---|
| `incident_id` | STRING | Stable UUID5 from service/env/anchor_signal_id |
| `service_id` / `environment` | STRING | Correlation keys |
| `severity` | STRING | Canonical severity from anchor alert |
| `status` | STRING | `open` \| `mitigating` \| `resolved` |
| `title` / `summary` | STRING | Human-readable incident text |
| `anchor_alert_id` / `anchor_signal_id` | STRING | Primary alert anchor |
| `correlation_key` | STRING | Silver correlation key |
| `window_start` / `window_end` | TIMESTAMP | Correlation window |
| `opened_at` / `updated_at` / `resolved_at` | TIMESTAMP | Lifecycle timestamps |
| `related_*_count` | INT | Counts by related signal type |
| `related_signal_ids` | STRING | JSON array |
| `signal_summaries` | STRING | JSON array of short summaries |
| `_batch_id` / `_processed_at` | provenance | |

### Status mapping

| Alert status (normalized) | Incident status |
|---|---|
| `resolved`, `closed`, `recovered` | `resolved` |
| `acknowledged`, `mitigating`, `investigating` | `mitigating` |
| other / null | `open` |

## `historical_rca`

| Column | Type | Description |
|---|---|---|
| `rca_id` | STRING | Stable id derived from incident_id + source |
| `incident_id` | STRING | FK-like link to incident_summary |
| `root_cause_summary` | STRING | Draft or curated RCA text |
| `contributing_factors` | STRING | JSON array |
| `resolution_summary` | STRING | Optional |
| `confidence` | DOUBLE | 0–1 heuristic for system drafts |
| `source` | STRING | `system_draft` \| `engineer` \| `promoted_diagnosis` |
| `evidence_refs` | STRING | JSON array of signal refs |

Phase 7 writes **`system_draft`** RCA rows from correlated signal evidence (not LLM). LLM diagnoses land later and may promote into this table.

## `knowledge_base` (Phase 8)

| Column | Type | Description |
|---|---|---|
| `article_id` | STRING | Stable UUID5 from source_type + ref + title |
| `title` / `body` | STRING | Article content |
| `service_id` / `environment` | STRING | Optional scope |
| `tags` | STRING | JSON array |
| `source` | STRING | Origin label (`engineer`, `approved_doc`, …) |
| `source_type` | STRING | `historical_rca` \| `approved_doc` \| `feedback` |
| `source_ref_id` | STRING | Upstream id/path |
| `approved` | BOOLEAN | Retrieval-ready when true |
| `confidence` | DOUBLE | Optional |
| `incident_id` | STRING | Optional link |
| `_batch_id` | STRING | Ingest batch |

Curation rules: see `docs/engineering/knowledge-base-phase8.md`. Feedback-derived articles are never auto-approved in v1.

## `engineer_feedback` (Phase 16 sync)

| Column | Type | Description |
|---|---|---|
| `feedback_id` | STRING | Primary key from Postgres |
| `diagnosis_id` / `incident_id` | STRING | Diagnosis linkage |
| `user_id` | STRING | Submitting engineer |
| `rating` | STRING | `agree` \| `disagree` \| `partial` |
| `corrected_root_cause` / `notes` | STRING | Optional correction text |
| `service_id` / `environment` | STRING | Enriched from incident at submit |
| `created_at` | TIMESTAMP | Submit time |
| `_synced_at` | TIMESTAMP | Sync job stamp |

Sync path: admin `GET /feedback/unsynced` → `databricks/notebooks/feedback_sync.py` MERGE → `POST /feedback/mark-synced`. See `docs/engineering/feedback-phase16.md`.

## Invariants

1. Gold never mutates Silver/Bronze.
2. `incident_id` is deterministic for the same anchor to support idempotent republish.
3. Knowledge corpus is approval-gated; unreviewed feedback cannot become `approved=true` automatically.
