-- AutoResolve AI — UC Volumes for landing and quarantine
-- Phase 4 infrastructure
--
-- Preferred pattern: Managed Volumes under the catalog for landing zones.
-- If enterprise policy requires external cloud paths, create an EXTERNAL LOCATION
-- first (see docs/databricks/volumes-and-landing.md) and bind volumes to it.
--
-- Default target: autoresolve_dev

-- Landing volume: Auto Loader source for raw telemetry files
CREATE VOLUME IF NOT EXISTS autoresolve_dev.bronze.landing
COMMENT 'Landing zone for logs/metrics/alerts/deployment event files (Auto Loader)';

-- Quarantine volume: unreadable / contract-failed raw files for operator review
CREATE VOLUME IF NOT EXISTS autoresolve_dev.bronze.quarantine
COMMENT 'Quarantine for unreadable or rejected ingest files';

-- Ops volume: job artifacts, temporary exports (non-PII preferred)
CREATE VOLUME IF NOT EXISTS autoresolve_dev.ops.artifacts
COMMENT 'Operational artifacts for pipeline jobs';

-- Canonical path examples (DBFS/UC volume URI form):
--   /Volumes/autoresolve_dev/bronze/landing/logs/
--   /Volumes/autoresolve_dev/bronze/landing/metrics/
--   /Volumes/autoresolve_dev/bronze/landing/alerts/
--   /Volumes/autoresolve_dev/bronze/landing/deployments/
--   /Volumes/autoresolve_dev/bronze/quarantine/
