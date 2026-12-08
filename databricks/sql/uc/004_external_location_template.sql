-- External location template (optional — only when Volumes cannot be managed-only)
-- Phase 4 infrastructure
--
-- Replace:
--   {{STORAGE_CREDENTIAL}} — UC storage credential name
--   {{EXTERNAL_URL}}       — e.g. abfss://container@account.dfs.core.windows.net/autoresolve/dev
--   {{LOCATION_NAME}}      — e.g. autoresolve_dev_landing_ext
--
-- CREATE EXTERNAL LOCATION IF NOT EXISTS {{LOCATION_NAME}}
-- URL '{{EXTERNAL_URL}}'
-- WITH (STORAGE CREDENTIAL `{{STORAGE_CREDENTIAL}}`)
-- COMMENT 'AutoResolve AI external landing location';
--
-- Then create an external volume bound to a subpath, or configure Auto Loader
-- to read the external location directly per docs/databricks/volumes-and-landing.md.

SELECT 'See docs/databricks/volumes-and-landing.md for external location procedure' AS notice;
