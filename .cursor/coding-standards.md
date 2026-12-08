# AutoResolve AI — Coding Standards

**Status:** Baseline (Phase 1)  
**Last Updated:** 2026-08-10

These standards apply to all production code in this repository. Tutorial-style or toy implementations are forbidden.

---

## 1. General Principles

1. **SOLID** — single responsibility, open/closed via extension points, explicit interfaces at boundaries.
2. **DRY** — shared logic lives in one module; do not copy pipelines or validators.
3. **Clean Architecture** — domain does not import frameworks; adapters implement ports.
4. **Fail fast, fail clearly** — validate inputs at boundaries; raise typed errors; log with context.
5. **Configuration-driven** — environment variables / config objects; no hardcoded workspace IDs, secrets, or endpoints in source.
6. **Documentation-driven** — public modules have module docstrings and `docs/` coverage for cross-cutting behavior.

Every module MUST include: documentation, tests, logging, validation, and exception handling.

---

## 2. Python (Backend, Databricks, Jobs)

### 2.1 Language & Style

- Python 3.11+ unless Databricks runtime constraints require a documented pin.
- Formatter & linter: **Ruff** (`ruff format`, `ruff check`) — locked in Phase 3.
- Type checker: `mypy` (strict where practical).
- Imports ordered; no wildcard imports.
- Prefer explicit types on public functions and Pydantic models.

### 2.2 Project Conventions

- Packages use `snake_case`; modules are small and cohesive.
- Exceptions: domain-specific exception hierarchy under `core/errors` or `domain/exceptions`.
- Logging: stdlib `logging` with structured extras (`extra={...}`) or approved JSON logger; never `print` in production paths.
- Retries: tenacity or equivalent with max attempts, exponential backoff, and jitter for network I/O.
- Time: timezone-aware UTC (`datetime` with `tzinfo=UTC`).

### 2.3 FastAPI

- Routers thin; business logic in application services.
- Request/response models are Pydantic v2 models in dedicated schema modules.
- Dependencies injected via `Depends`; no global mutable service singletons without lifecycle control.
- HTTP error mapping centralized; do not leak stack traces to clients in production.
- Auth: JWT bearer scheme; protect routes by default except health/docs as explicitly allowed.

### 2.4 SQLAlchemy & Alembic

- Models separated from schemas.
- Repositories encapsulate queries; services do not embed raw SQL unless justified (then parameterized).
- Alembic migrations are forward-only in shared branches; review destructive migrations.
- Sessions scoped per request; commit at use-case boundary.

### 2.5 PySpark / Databricks

- Prefer declarative DLT with expectations for medallion transforms.
- Deterministic column names; document contracts in `docs/data-contracts/`.
- No wide `SELECT *` in Gold-facing curated views without justification.
- Notebooks are orchestration/entrypoints; reusable logic lives in importable Python packages under `databricks/` or shared libs.
- Unity Catalog three-level namespace: `catalog.schema.table`.

### 2.6 Testing (Python)

- `pytest` for unit and integration tests.
- Unit tests mock external systems (Databricks, LLM, Vector Search).
- Integration tests marked and runnable in CI with services (Postgres) via Compose.
- Minimum: happy path + validation failure + permission failure for each API use case as implemented.

---

## 3. TypeScript / React (Frontend)

### 3.1 Language & Style

- TypeScript strict mode (`strict: true`).
- Bundler: **Vite**; unit tests: **Vitest**; lint: **ESLint** + Prettier (locked in Phase 3).
- No `any` unless isolated and justified with comment; prefer `unknown` + narrowing.
- Components: function components; hooks for side effects.

### 3.2 UI Stack

- Tailwind CSS for styling; design tokens via CSS variables where shared.
- Shadcn UI for interactive primitives; do not fork components casually.
- React Query for server state; local UI state stays local.
- Forms: validated (e.g., zod) before submit.

### 3.3 Structure

- Feature-based folders (`features/incidents`, `features/auth`, …) plus shared `components/`, `lib/`, `hooks/`.
- API client typed to backend OpenAPI or hand-maintained DTO types kept in sync.
- Auth token storage: prefer secure, documented approach (memory + refresh cookie pattern when implemented); never log tokens.

### 3.4 Testing (Frontend)

- Unit tests for hooks/utils (Vitest/Jest as chosen in Phase 3).
- Component tests for critical flows (login gate, incident list, diagnosis view).
- No screenshot-only “tests” as the sole quality gate.

---

## 4. SQL & Data Contracts

- Delta table contracts documented with column name, type, nullability, description, owner.
- Breaking contract changes require versioned views or dual-write period + ADR.
- Quarantine invalid records; do not silently drop without metrics.

---

## 5. API Design

- RESTful resource naming: `/api/v1/incidents`, `/api/v1/incidents/{id}/diagnosis`
- Consistent error envelope: `code`, `message`, `details`, `request_id`
- Pagination: cursor or limit/offset — pick one style and keep it.
- Idempotency keys for diagnosis-triggering POST where retries are expected.
- OpenAPI generated from FastAPI; keep examples accurate.

---

## 6. Security Coding Standards

- Never commit `.env` with secrets; provide `.env.example` only.
- Hash passwords with a modern KDF (argon2id preferred).
- Sanitize logs (redact Authorization, cookies, secrets, PII fields).
- Use parameterized queries always.
- Validate and bound all external LLM/tool inputs and outputs.
- CORS and cookie flags appropriate per environment.

---

## 7. Git & Review Hygiene

- Small, purposeful commits when requested by the user.
- PR descriptions explain why and risk.
- Do not commit generated secrets, large binary dumps, or local `.databricks` credentials.
- Keep diffs focused; no unrelated reformatting.

---

## 8. Documentation Standards

- Module-level docstring describing responsibility and non-goals.
- `docs/` updated when behavior visible to operators or integrators changes.
- README phase status updated at each completed phase.
- ADRs for material architectural decisions.

---

## 9. Performance & Reliability

- Avoid N+1 queries; use explicit loading strategies.
- Bound LLM and vector retrieval timeouts; degrade gracefully with clear errors.
- Pipeline jobs must be idempotent and restart-safe.
- Use bulk operations for Spark writes; coalesce/partition intentionally.

---

## 10. Definition of Done (Code)

A change is done only when:

1. It compiles / typechecks.
2. Tests covering new behavior pass.
3. Linters pass for touched languages.
4. Docs updated if contracts/UX/ops changed.
5. Logging and error paths exist for new I/O boundaries.
6. No secrets introduced.
