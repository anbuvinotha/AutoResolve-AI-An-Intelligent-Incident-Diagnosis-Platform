# Repository structure (Phase 3)

## Target tree

```
.
├── .cursor/                 # Project instructions (immutable)
├── .github/workflows/       # CI scaffold (expanded Phase 20)
├── backend/                 # FastAPI Clean Architecture package
├── frontend/                # React + TypeScript SPA
├── databricks/              # UC SQL, pipelines, jobs, dbx helpers
├── infra/                   # Docker/Compose (Phase 19)
├── docs/                    # Product & engineering docs
├── tests/                   # Cross-cutting e2e/contracts (Phase 21)
├── .env.example
├── .gitignore
└── README.md
```

## Tooling locks (Phase 3)

| Area | Choice |
|---|---|
| Python lint/format | **Ruff** |
| Python types | **mypy** (strict) |
| Python tests | **pytest** |
| Frontend bundler | **Vite** |
| Frontend test | **Vitest** |
| Frontend lint | **ESLint** + Prettier |

## Explicit non-claims

This phase creates an importable scaffold and verifies toolchain health (health routes, naming helpers, frontend build). It does **not** deliver production incident diagnosis, Databricks pipelines, auth, or Docker runtime — those are later phases.
