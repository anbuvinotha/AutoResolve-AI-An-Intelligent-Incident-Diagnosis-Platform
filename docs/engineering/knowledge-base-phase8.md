# Historical Knowledge Base (Phase 8)

**Status:** COMPLETE (curation + ingest offline; run after Gold RCA exists)

## Purpose

Populate `gold.knowledge_base` from:

1. **historical_rca** — engineer/promoted → approved; qualifying resolved `system_draft` → unapproved candidates
2. **approved docs** — markdown/JSON playbooks (auto-approved)
3. **engineer_feedback** — agree/partial + corrected root cause → **unapproved** candidates only (v1 approval-gated)

## Curation rules (binding)

| Source | Eligibility | `approved` |
|---|---|---|
| RCA `engineer` / `promoted_diagnosis` | always (when present) | `true` (default) |
| RCA `system_draft` | `status=resolved` AND `confidence >= min_rca_confidence` | `false` |
| Approved doc files | non-empty title/body | `true` |
| Feedback | `rating in {agree,partial}` AND corrected_root_cause present | `false` (never auto-true in v1) |

## Artifacts

| Artifact | Path |
|---|---|
| DDL extension | `databricks/sql/gold/002_knowledge_base_curation.sql` |
| Package | `databricks/src/autoresolve_dbx/knowledge/` |
| Notebook | `databricks/notebooks/knowledge_ingest.py` |
| Samples | `databricks/sample_data/knowledge/` |

## Workspace run

1. Apply `002_knowledge_base_curation.sql`.
2. Copy sample docs to the configured volume path (or pass a workspace files path).
3. Run `knowledge_ingest` notebook after Gold RCA publish.
4. Query approved vs candidate articles.

## Next

Phase 9 — Embeddings over Gold knowledge / RCA corpora.
