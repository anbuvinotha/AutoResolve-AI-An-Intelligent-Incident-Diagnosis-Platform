-- Phase 10 — Vector Search sync operational watermark (dev defaults)

CREATE TABLE IF NOT EXISTS autoresolve_dev.ai.vector_search_sync_watermark (
  index_name STRING NOT NULL,
  embedding_version STRING NOT NULL,
  source_table STRING NOT NULL,
  last_sync_at TIMESTAMP NOT NULL,
  documents_synced INT NOT NULL,
  status STRING NOT NULL COMMENT 'succeeded|failed|skipped',
  detail STRING,
  _batch_id STRING NOT NULL,
  CONSTRAINT pk_vector_search_sync_watermark PRIMARY KEY (index_name, embedding_version)
)
USING DELTA
COMMENT 'Operational watermark for Databricks Vector Search index sync'
TBLPROPERTIES ('quality' = 'ai');
