-- Phase 8 — extend gold.knowledge_base for curation provenance
-- Safe additive columns for existing Phase 7 shell.

ALTER TABLE autoresolve_dev.gold.knowledge_base
  ADD COLUMNS (
    source_type STRING COMMENT 'historical_rca|approved_doc|feedback',
    source_ref_id STRING COMMENT 'rca_id, doc path/id, or feedback_id',
    confidence DOUBLE COMMENT 'Optional confidence from RCA/feedback heuristics',
    incident_id STRING COMMENT 'Related incident when derived from RCA/feedback',
    _batch_id STRING COMMENT 'Knowledge ingest batch id'
  );
