-- Enrich gold.engineer_feedback for knowledge curation (Phase 16)
-- Apply after 001_gold_tables.sql

ALTER TABLE autoresolve_dev.gold.engineer_feedback
  ADD COLUMNS (
    service_id STRING COMMENT 'Optional service scope from incident at feedback time',
    environment STRING COMMENT 'Optional environment scope from incident at feedback time'
  );
