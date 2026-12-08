-- AutoResolve AI — Gold serving marts (dev defaults)
-- Phase 7: incident_summary + historical_rca (+ serving shells for feedback/knowledge)

CREATE TABLE IF NOT EXISTS autoresolve_dev.gold.incident_summary (
  incident_id STRING NOT NULL,
  service_id STRING NOT NULL,
  environment STRING NOT NULL,
  severity STRING NOT NULL,
  status STRING NOT NULL,
  title STRING,
  summary STRING,
  anchor_alert_id STRING,
  anchor_signal_id STRING NOT NULL,
  correlation_key STRING NOT NULL,
  window_start TIMESTAMP NOT NULL,
  window_end TIMESTAMP NOT NULL,
  opened_at TIMESTAMP NOT NULL,
  updated_at TIMESTAMP NOT NULL,
  resolved_at TIMESTAMP,
  related_log_count INT NOT NULL,
  related_metric_count INT NOT NULL,
  related_deployment_count INT NOT NULL,
  related_alert_count INT NOT NULL,
  related_signal_ids STRING COMMENT 'JSON array of related signal ids',
  signal_summaries STRING COMMENT 'JSON array of short related signal summaries',
  _batch_id STRING NOT NULL,
  _processed_at TIMESTAMP NOT NULL,
  CONSTRAINT pk_incident_summary PRIMARY KEY (incident_id)
)
USING DELTA
COMMENT 'Gold canonical incidents for API/UI'
TBLPROPERTIES ('quality' = 'gold', 'delta.enableChangeDataFeed' = 'true');

CREATE TABLE IF NOT EXISTS autoresolve_dev.gold.historical_rca (
  rca_id STRING NOT NULL,
  incident_id STRING NOT NULL,
  service_id STRING NOT NULL,
  environment STRING NOT NULL,
  root_cause_summary STRING NOT NULL,
  contributing_factors STRING COMMENT 'JSON array',
  resolution_summary STRING,
  confidence DOUBLE,
  source STRING NOT NULL COMMENT 'system_draft|engineer|promoted_diagnosis',
  evidence_refs STRING COMMENT 'JSON array of evidence references',
  severity STRING,
  status STRING,
  created_at TIMESTAMP NOT NULL,
  updated_at TIMESTAMP NOT NULL,
  _batch_id STRING NOT NULL,
  CONSTRAINT pk_historical_rca PRIMARY KEY (rca_id)
)
USING DELTA
COMMENT 'Gold historical / draft RCA records for serving and later RAG'
TBLPROPERTIES ('quality' = 'gold', 'delta.enableChangeDataFeed' = 'true');

-- Serving shells (population in later phases)
CREATE TABLE IF NOT EXISTS autoresolve_dev.gold.knowledge_base (
  article_id STRING NOT NULL,
  title STRING NOT NULL,
  body STRING NOT NULL,
  service_id STRING,
  environment STRING,
  tags STRING COMMENT 'JSON array',
  source STRING NOT NULL,
  approved BOOLEAN NOT NULL,
  created_at TIMESTAMP NOT NULL,
  updated_at TIMESTAMP NOT NULL,
  CONSTRAINT pk_knowledge_base PRIMARY KEY (article_id)
)
USING DELTA
COMMENT 'Gold knowledge articles — curation logic in Phase 8'
TBLPROPERTIES ('quality' = 'gold', 'delta.enableChangeDataFeed' = 'true');

CREATE TABLE IF NOT EXISTS autoresolve_dev.gold.engineer_feedback (
  feedback_id STRING NOT NULL,
  diagnosis_id STRING NOT NULL,
  incident_id STRING NOT NULL,
  user_id STRING,
  rating STRING NOT NULL COMMENT 'agree|disagree|partial',
  corrected_root_cause STRING,
  notes STRING,
  service_id STRING,
  environment STRING,
  created_at TIMESTAMP NOT NULL,
  _synced_at TIMESTAMP NOT NULL,
  CONSTRAINT pk_engineer_feedback PRIMARY KEY (feedback_id)
)
USING DELTA
COMMENT 'Gold feedback mart — synced from PostgreSQL in Phase 16'
TBLPROPERTIES ('quality' = 'gold', 'delta.enableChangeDataFeed' = 'true');
