-- AutoResolve AI — Silver curated tables (dev defaults)
-- Phase 6

CREATE TABLE IF NOT EXISTS autoresolve_dev.silver.normalized_logs (
  signal_id STRING NOT NULL,
  service_id STRING NOT NULL,
  environment STRING NOT NULL,
  event_time TIMESTAMP NOT NULL,
  severity STRING,
  message STRING,
  trace_id STRING,
  correlation_id STRING,
  raw_payload STRING NOT NULL,
  bronze_source_file STRING,
  bronze_batch_id STRING NOT NULL,
  _ingested_at TIMESTAMP NOT NULL,
  _processed_at TIMESTAMP NOT NULL,
  CONSTRAINT pk_normalized_logs PRIMARY KEY (signal_id)
)
USING DELTA
COMMENT 'Silver normalized log events'
TBLPROPERTIES ('quality' = 'silver', 'delta.enableChangeDataFeed' = 'true');

CREATE TABLE IF NOT EXISTS autoresolve_dev.silver.normalized_metrics (
  signal_id STRING NOT NULL,
  service_id STRING NOT NULL,
  environment STRING NOT NULL,
  event_time TIMESTAMP NOT NULL,
  metric_name STRING NOT NULL,
  metric_value DOUBLE,
  unit STRING,
  trace_id STRING,
  correlation_id STRING,
  raw_payload STRING NOT NULL,
  bronze_source_file STRING,
  bronze_batch_id STRING NOT NULL,
  _ingested_at TIMESTAMP NOT NULL,
  _processed_at TIMESTAMP NOT NULL,
  CONSTRAINT pk_normalized_metrics PRIMARY KEY (signal_id)
)
USING DELTA
COMMENT 'Silver normalized metrics'
TBLPROPERTIES ('quality' = 'silver', 'delta.enableChangeDataFeed' = 'true');

CREATE TABLE IF NOT EXISTS autoresolve_dev.silver.normalized_alerts (
  signal_id STRING NOT NULL,
  service_id STRING NOT NULL,
  environment STRING NOT NULL,
  event_time TIMESTAMP NOT NULL,
  alert_id STRING,
  severity STRING NOT NULL,
  title STRING,
  status STRING,
  trace_id STRING,
  correlation_id STRING,
  raw_payload STRING NOT NULL,
  bronze_source_file STRING,
  bronze_batch_id STRING NOT NULL,
  _ingested_at TIMESTAMP NOT NULL,
  _processed_at TIMESTAMP NOT NULL,
  CONSTRAINT pk_normalized_alerts PRIMARY KEY (signal_id)
)
USING DELTA
COMMENT 'Silver normalized alerts'
TBLPROPERTIES ('quality' = 'silver', 'delta.enableChangeDataFeed' = 'true');

CREATE TABLE IF NOT EXISTS autoresolve_dev.silver.deployment_events (
  signal_id STRING NOT NULL,
  service_id STRING NOT NULL,
  environment STRING NOT NULL,
  event_time TIMESTAMP NOT NULL,
  deploy_id STRING,
  version STRING,
  deploy_status STRING,
  trace_id STRING,
  correlation_id STRING,
  raw_payload STRING NOT NULL,
  bronze_source_file STRING,
  bronze_batch_id STRING NOT NULL,
  _ingested_at TIMESTAMP NOT NULL,
  _processed_at TIMESTAMP NOT NULL,
  CONSTRAINT pk_deployment_events PRIMARY KEY (signal_id)
)
USING DELTA
COMMENT 'Silver normalized deployment / change events'
TBLPROPERTIES ('quality' = 'silver', 'delta.enableChangeDataFeed' = 'true');

CREATE TABLE IF NOT EXISTS autoresolve_dev.silver.correlated_signals (
  correlation_key STRING NOT NULL,
  anchor_signal_id STRING NOT NULL,
  anchor_alert_id STRING,
  service_id STRING NOT NULL,
  environment STRING NOT NULL,
  window_start TIMESTAMP NOT NULL,
  window_end TIMESTAMP NOT NULL,
  related_signal_id STRING NOT NULL,
  related_signal_type STRING NOT NULL,
  related_event_time TIMESTAMP NOT NULL,
  severity STRING,
  summary STRING,
  _batch_id STRING NOT NULL,
  _processed_at TIMESTAMP NOT NULL
)
USING DELTA
COMMENT 'Silver correlated signals around alert anchors within configured time windows'
TBLPROPERTIES ('quality' = 'silver', 'delta.enableChangeDataFeed' = 'true');

CREATE TABLE IF NOT EXISTS autoresolve_dev.silver.data_quality_quarantine (
  quarantine_id STRING NOT NULL,
  source_table STRING NOT NULL,
  signal_id STRING,
  reason_code STRING NOT NULL,
  reason_detail STRING,
  raw_payload STRING,
  bronze_batch_id STRING,
  recorded_at TIMESTAMP NOT NULL,
  CONSTRAINT pk_silver_dq_quarantine PRIMARY KEY (quarantine_id)
)
USING DELTA
COMMENT 'Silver records that failed validation expectations'
TBLPROPERTIES ('quality' = 'silver');
