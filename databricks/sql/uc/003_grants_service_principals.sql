-- AutoResolve AI — least-privilege grants for service principals and groups
-- Phase 4 infrastructure
--
-- REPLACE placeholders before apply:
--   {{PIPELINE_SP}}  — SP used by Workflows / DLT (read landing, write bronze/silver/gold/ai/ops)
--   {{API_SP}}       — SP used by FastAPI / SQL Warehouse reads (SELECT on gold + ai as needed)
--   {{ENGINEERS_GROUP}} — human engineer group (read silver/gold; no bronze mutate in prod)
--   {{ADMINS_GROUP}} — platform admins
--
-- Default catalog shown: autoresolve_dev

-- Catalog usage
GRANT USE CATALOG ON CATALOG autoresolve_dev TO `{{PIPELINE_SP}}`;
GRANT USE CATALOG ON CATALOG autoresolve_dev TO `{{API_SP}}`;
GRANT USE CATALOG ON CATALOG autoresolve_dev TO `{{ENGINEERS_GROUP}}`;
GRANT USE CATALOG ON CATALOG autoresolve_dev TO `{{ADMINS_GROUP}}`;

-- Schema usage
GRANT USE SCHEMA ON SCHEMA autoresolve_dev.bronze TO `{{PIPELINE_SP}}`;
GRANT USE SCHEMA ON SCHEMA autoresolve_dev.silver TO `{{PIPELINE_SP}}`;
GRANT USE SCHEMA ON SCHEMA autoresolve_dev.gold TO `{{PIPELINE_SP}}`;
GRANT USE SCHEMA ON SCHEMA autoresolve_dev.ai TO `{{PIPELINE_SP}}`;
GRANT USE SCHEMA ON SCHEMA autoresolve_dev.ops TO `{{PIPELINE_SP}}`;

GRANT USE SCHEMA ON SCHEMA autoresolve_dev.gold TO `{{API_SP}}`;
GRANT USE SCHEMA ON SCHEMA autoresolve_dev.ai TO `{{API_SP}}`;

GRANT USE SCHEMA ON SCHEMA autoresolve_dev.silver TO `{{ENGINEERS_GROUP}}`;
GRANT USE SCHEMA ON SCHEMA autoresolve_dev.gold TO `{{ENGINEERS_GROUP}}`;
GRANT USE SCHEMA ON SCHEMA autoresolve_dev.ops TO `{{ENGINEERS_GROUP}}`;

-- Pipeline SP: mutate medallion + volumes
GRANT CREATE TABLE ON SCHEMA autoresolve_dev.bronze TO `{{PIPELINE_SP}}`;
GRANT CREATE TABLE ON SCHEMA autoresolve_dev.silver TO `{{PIPELINE_SP}}`;
GRANT CREATE TABLE ON SCHEMA autoresolve_dev.gold TO `{{PIPELINE_SP}}`;
GRANT CREATE TABLE ON SCHEMA autoresolve_dev.ai TO `{{PIPELINE_SP}}`;
GRANT CREATE TABLE ON SCHEMA autoresolve_dev.ops TO `{{PIPELINE_SP}}`;

GRANT MODIFY ON SCHEMA autoresolve_dev.bronze TO `{{PIPELINE_SP}}`;
GRANT MODIFY ON SCHEMA autoresolve_dev.silver TO `{{PIPELINE_SP}}`;
GRANT MODIFY ON SCHEMA autoresolve_dev.gold TO `{{PIPELINE_SP}}`;
GRANT MODIFY ON SCHEMA autoresolve_dev.ai TO `{{PIPELINE_SP}}`;
GRANT MODIFY ON SCHEMA autoresolve_dev.ops TO `{{PIPELINE_SP}}`;

GRANT READ VOLUME ON VOLUME autoresolve_dev.bronze.landing TO `{{PIPELINE_SP}}`;
GRANT WRITE VOLUME ON VOLUME autoresolve_dev.bronze.landing TO `{{PIPELINE_SP}}`;
GRANT READ VOLUME ON VOLUME autoresolve_dev.bronze.quarantine TO `{{PIPELINE_SP}}`;
GRANT WRITE VOLUME ON VOLUME autoresolve_dev.bronze.quarantine TO `{{PIPELINE_SP}}`;
GRANT READ VOLUME ON VOLUME autoresolve_dev.ops.artifacts TO `{{PIPELINE_SP}}`;
GRANT WRITE VOLUME ON VOLUME autoresolve_dev.ops.artifacts TO `{{PIPELINE_SP}}`;

-- API SP: read curated serving data only
GRANT SELECT ON SCHEMA autoresolve_dev.gold TO `{{API_SP}}`;
GRANT SELECT ON SCHEMA autoresolve_dev.ai TO `{{API_SP}}`;

-- Engineers: read curated + ops; no production bronze writes
GRANT SELECT ON SCHEMA autoresolve_dev.silver TO `{{ENGINEERS_GROUP}}`;
GRANT SELECT ON SCHEMA autoresolve_dev.gold TO `{{ENGINEERS_GROUP}}`;
GRANT SELECT ON SCHEMA autoresolve_dev.ops TO `{{ENGINEERS_GROUP}}`;
GRANT READ VOLUME ON VOLUME autoresolve_dev.bronze.quarantine TO `{{ENGINEERS_GROUP}}`;

-- Admins retain manage privileges via metastore/account policies; explicit grant example:
GRANT ALL PRIVILEGES ON CATALOG autoresolve_dev TO `{{ADMINS_GROUP}}`;
