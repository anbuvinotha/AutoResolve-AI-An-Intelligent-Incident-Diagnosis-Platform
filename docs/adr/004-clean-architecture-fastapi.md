# ADR-004: Clean Architecture for FastAPI Backend

**Status:** Accepted  
**Date:** 2026-08-10

## Context

The API must integrate PostgreSQL, Databricks SQL Warehouse, Vector Search, and Model Serving while remaining testable and maintainable. Framework lock-in at the domain core would slow change and inflate mock complexity.

## Decision

Structure the backend using Clean Architecture / hexagonal boundaries:

- `domain` — entities, value objects, ports
- `application` — use cases/services
- `infrastructure` — SQLAlchemy, Databricks/LLM/vector adapters
- `api` — FastAPI routers and dependency injection

Repository Pattern for persistence; Ports & Adapters for external AI/data systems.

## Consequences

- Domain logic unit-testable without Databricks/LLM
- Slightly more boilerplate than a flat FastAPI layout
- Enforces dependency rule and long-term replaceability of vendors/adapters
