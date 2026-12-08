# ADR-002: PostgreSQL for Transactional Application State

**Status:** Accepted  
**Date:** 2026-08-10

## Context

The React dashboard and FastAPI backend require low-latency transactional storage for users, authentication artifacts, feedback submissions, and audit events. Lakehouse tables are optimized for analytical throughput, not fine-grained OLTP auth workloads.

## Decision

Use **PostgreSQL** as the system of record for application transactional state, accessed via SQLAlchemy and evolved with Alembic.

Databricks remains the system of record for telemetry, incident analytical marts, and RAG corpora. Feedback may be synchronized from PostgreSQL into Gold for analytics and knowledge improvement.

## Consequences

- Clear CQRS-style boundary between OLTP and OLAP
- Docker Compose can provide local Postgres parity
- Requires sync/ETL design for feedback → Gold (Phase 16+)
- Avoids overloading Databricks with session-level auth traffic
