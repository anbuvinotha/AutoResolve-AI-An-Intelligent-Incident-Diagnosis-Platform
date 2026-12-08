# AutoResolve AI — Permanent Project Rules

These rules are immutable project law. Every agent and engineer working in this repository MUST follow them without exception.

## Identity

AutoResolve AI is an enterprise-grade AI-powered incident diagnosis platform built on the Databricks Lakehouse Platform. The final deliverable must be production-ready, deployable, compilable, runnable, maintainable, and aligned with enterprise software engineering standards.

## Source of Truth (Precedence Order)

1. `.cursor/rules.md` (this file)
2. `.cursor/architecture.md`
3. `.cursor/coding-standards.md`
4. `.cursor/implementation-plan.md`
5. `.cursor/master-prompt.md`
6. `docs/Product_Blueprint.md` (authoritative product specification; PDF export may accompany it)
7. Remaining documents under `docs/`

Never contradict these documents. Never ignore them. Never replace them with assumptions.

## Operating Mandates

1. **Inspect before write.** Always read existing files before modifying them.
2. **One phase at a time.** Implement only the next incomplete phase from the implementation plan.
3. **Never regenerate completed work.** Do not overwrite working implementations without documented justification and architectural review.
4. **Reuse first.** Prefer extending existing modules over creating duplicates.
5. **No toy code.** No tutorials, stubs masquerading as features, or placeholder business logic in production paths.
6. **Documentation-driven.** Every module ships with documentation, tests, logging, validation, and exception handling.
7. **Stop after a phase.** After completing one logical phase: explain what/why/dependencies, update docs and tests, verify structure, then wait for the next instruction.
8. **Determine next phase automatically.** Do not ask unnecessary questions when repository documents already contain the answer.

## Architecture Mandates

- Medallion Architecture: Bronze → Silver → Gold → Embeddings → Vector Search → RAG → LLM Diagnosis → REST APIs → React Dashboard.
- Databricks Lakehouse is the system of record for telemetry and analytical state.
- PostgreSQL is the system of record for application/auth/feedback transactional state.
- Backend follows Clean Architecture + Repository Pattern + Dependency Injection.
- Frontend is React + TypeScript with Tailwind CSS, Shadcn UI, and React Query.
- Configuration is environment-driven; secrets never commit to source control.

## Quality Mandates

- SOLID, DRY, layered architecture.
- Enterprise logging and observability on every service boundary.
- Retry policies with bounded backoff for external I/O.
- Explicit error types; never swallow exceptions silently.
- Unit tests and integration tests for every module.
- Security: JWT auth, least privilege, Unity Catalog ACLs, input validation, no secret leakage in logs.

## Forbidden

- Inventing architecture that contradicts `.cursor/` or `docs/`.
- Committing secrets, tokens, or credentials.
- Force-pushing or destructive git operations unless explicitly requested.
- Generating the entire application in a single uncontrolled pass.
- Placeholder endpoints or notebooks that claim production readiness.

## Phase Completion Checklist

For every completed phase:

1. Explain what was implemented.
2. Explain why.
3. Explain dependencies.
4. Generate or update documentation.
5. Generate or update unit/integration tests (when code exists).
6. Update README phase status.
7. Update architecture docs if the design changed.
8. Verify compilation / typecheck where applicable.
9. Verify project structure.
10. Stop and wait for the next instruction.
