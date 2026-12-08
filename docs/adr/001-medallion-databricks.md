# ADR-001: Medallion Architecture on Databricks

**Status:** Accepted  
**Date:** 2026-08-10

## Context

AutoResolve AI must ingest heterogeneous operational telemetry (logs, metrics, alerts, deployment events), improve data quality progressively, and serve curated datasets to AI retrieval and APIs. The organization standardizes on Databricks Lakehouse capabilities (Unity Catalog, Delta, DLT, Auto Loader, Workflows).

## Decision

Adopt Medallion Architecture on Databricks:

- **Bronze:** raw append-only ingest with metadata
- **Silver:** cleaned, validated, normalized, correlated signals
- **Gold:** incident summaries, historical RCA, knowledge base, feedback-serving marts

Unity Catalog governs all objects. DLT is preferred for declarative medallion transforms; Workflows orchestrate non-DLT jobs (embeddings, index sync, maintenance).

## Consequences

- Clear data quality boundaries and quarantine strategy
- Independent scaling of analytics from the API tier
- Requires Databricks workspace, UC metastore, and operational ownership of pipelines
- Application MUST treat Gold (and Vector Search) as analytical sources of truth for incidents/knowledge
