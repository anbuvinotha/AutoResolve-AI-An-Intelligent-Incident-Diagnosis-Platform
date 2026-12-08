-- AutoResolve AI — Unity Catalog catalog + schemas
-- Phase 4 infrastructure
--
-- Default target: autoresolve_dev
-- For staging/prod, re-render via:
--   python databricks/scripts/render_uc_ddl.py --env staging
--
-- Prerequisites:
--   * Metastore admin (or catalog create privilege)
--   * Storage credential / external location if using cloud storage-backed catalog

CREATE CATALOG IF NOT EXISTS autoresolve_dev
COMMENT 'AutoResolve AI Lakehouse catalog (dev)';

CREATE SCHEMA IF NOT EXISTS autoresolve_dev.bronze
COMMENT 'Bronze: raw append-only telemetry landing tables';

CREATE SCHEMA IF NOT EXISTS autoresolve_dev.silver
COMMENT 'Silver: cleaned, validated, normalized, correlated signals';

CREATE SCHEMA IF NOT EXISTS autoresolve_dev.gold
COMMENT 'Gold: incident summaries, RCA, knowledge, feedback marts';

CREATE SCHEMA IF NOT EXISTS autoresolve_dev.ai
COMMENT 'AI: embedding corpora, watermarks, vector sync sources';

CREATE SCHEMA IF NOT EXISTS autoresolve_dev.ops
COMMENT 'Ops: pipeline control, quarantine views, run metadata';
