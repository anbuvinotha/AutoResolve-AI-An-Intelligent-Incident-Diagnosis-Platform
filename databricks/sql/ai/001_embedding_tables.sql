-- AutoResolve AI — AI schema tables for embeddings (dev defaults)
-- Phase 9

CREATE TABLE IF NOT EXISTS autoresolve_dev.ai.embedding_documents (
  doc_id STRING NOT NULL COMMENT 'Stable chunk document id',
  source_type STRING NOT NULL COMMENT 'knowledge_base|historical_rca',
  source_id STRING NOT NULL COMMENT 'article_id or rca_id',
  chunk_index INT NOT NULL,
  text STRING NOT NULL,
  content_hash STRING NOT NULL,
  embedding ARRAY<FLOAT> COMMENT 'Dense embedding vector',
  embedding_model STRING NOT NULL,
  embedding_version STRING NOT NULL,
  embedding_dim INT NOT NULL,
  service_id STRING,
  environment STRING,
  severity STRING,
  approved BOOLEAN,
  incident_id STRING,
  metadata STRING COMMENT 'JSON metadata for filters / provenance',
  source_updated_at TIMESTAMP,
  embedded_at TIMESTAMP NOT NULL,
  _batch_id STRING NOT NULL,
  CONSTRAINT pk_embedding_documents PRIMARY KEY (doc_id)
)
USING DELTA
COMMENT 'Chunked Gold corpus with embeddings for Vector Search sync'
TBLPROPERTIES (
  'quality' = 'ai',
  'delta.enableChangeDataFeed' = 'true'
);

CREATE TABLE IF NOT EXISTS autoresolve_dev.ai.embedding_job_watermark (
  job_name STRING NOT NULL,
  embedding_model STRING NOT NULL,
  embedding_version STRING NOT NULL,
  last_success_at TIMESTAMP NOT NULL,
  last_source_updated_at TIMESTAMP,
  documents_written INT NOT NULL,
  chunks_written INT NOT NULL,
  status STRING NOT NULL COMMENT 'succeeded|failed',
  detail STRING,
  _batch_id STRING NOT NULL,
  CONSTRAINT pk_embedding_job_watermark PRIMARY KEY (job_name, embedding_version)
)
USING DELTA
COMMENT 'Incremental embedding job watermarks and version tracking'
TBLPROPERTIES ('quality' = 'ai');
