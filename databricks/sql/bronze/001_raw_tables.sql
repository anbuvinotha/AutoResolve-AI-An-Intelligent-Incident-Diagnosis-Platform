-- AutoResolve AI — Bronze raw tables (dev defaults)
-- Phase 5
-- Re-render for other envs by substituting catalog name autoresolve_{env}.

CREATE TABLE IF NOT EXISTS autoresolve_dev.bronze.raw_logs (
  raw_payload STRING NOT NULL COMMENT 'Raw log record payload (JSON or text)',
  _ingested_at TIMESTAMP NOT NULL COMMENT 'Ingestion timestamp (UTC)',
  _source_system STRING NOT NULL COMMENT 'Upstream system / exporter identity',
  _source_file STRING COMMENT 'Source file path from Auto Loader metadata',
  _batch_id STRING NOT NULL COMMENT 'Ingest batch identifier'
)
USING DELTA
COMMENT 'Bronze raw application/platform/job logs'
TBLPROPERTIES (
  'delta.enableChangeDataFeed' = 'true',
  'quality' = 'bronze'
);

CREATE TABLE IF NOT EXISTS autoresolve_dev.bronze.raw_metrics (
  raw_payload STRING NOT NULL COMMENT 'Raw metric record payload (JSON or text)',
  _ingested_at TIMESTAMP NOT NULL COMMENT 'Ingestion timestamp (UTC)',
  _source_system STRING NOT NULL COMMENT 'Upstream system / exporter identity',
  _source_file STRING COMMENT 'Source file path from Auto Loader metadata',
  _batch_id STRING NOT NULL COMMENT 'Ingest batch identifier'
)
USING DELTA
COMMENT 'Bronze raw metrics'
TBLPROPERTIES (
  'delta.enableChangeDataFeed' = 'true',
  'quality' = 'bronze'
);

CREATE TABLE IF NOT EXISTS autoresolve_dev.bronze.raw_alerts (
  raw_payload STRING NOT NULL COMMENT 'Raw alert record payload (JSON or text)',
  _ingested_at TIMESTAMP NOT NULL COMMENT 'Ingestion timestamp (UTC)',
  _source_system STRING NOT NULL COMMENT 'Upstream system / exporter identity',
  _source_file STRING COMMENT 'Source file path from Auto Loader metadata',
  _batch_id STRING NOT NULL COMMENT 'Ingest batch identifier'
)
USING DELTA
COMMENT 'Bronze raw alerts'
TBLPROPERTIES (
  'delta.enableChangeDataFeed' = 'true',
  'quality' = 'bronze'
);

CREATE TABLE IF NOT EXISTS autoresolve_dev.bronze.raw_deployment_events (
  raw_payload STRING NOT NULL COMMENT 'Raw deployment/change event payload (JSON or text)',
  _ingested_at TIMESTAMP NOT NULL COMMENT 'Ingestion timestamp (UTC)',
  _source_system STRING NOT NULL COMMENT 'Upstream system / exporter identity',
  _source_file STRING COMMENT 'Source file path from Auto Loader metadata',
  _batch_id STRING NOT NULL COMMENT 'Ingest batch identifier'
)
USING DELTA
COMMENT 'Bronze raw deployment / change events'
TBLPROPERTIES (
  'delta.enableChangeDataFeed' = 'true',
  'quality' = 'bronze'
);

CREATE TABLE IF NOT EXISTS autoresolve_dev.ops.bronze_quarantine_files (
  quarantine_id STRING NOT NULL COMMENT 'Quarantine event id',
  source_domain STRING NOT NULL COMMENT 'logs|metrics|alerts|deployments',
  source_file STRING COMMENT 'Original or rescued file path',
  quarantine_path STRING COMMENT 'Path under bronze.quarantine volume',
  reason_code STRING NOT NULL COMMENT 'Machine-readable reason',
  reason_detail STRING COMMENT 'Human-readable detail',
  batch_id STRING,
  recorded_at TIMESTAMP NOT NULL,
  CONSTRAINT pk_bronze_quarantine PRIMARY KEY (quarantine_id)
)
USING DELTA
COMMENT 'Metadata for files/records quarantined during Bronze ingest'
TBLPROPERTIES (
  'quality' = 'ops'
);
