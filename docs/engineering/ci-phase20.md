# CI/CD (Phase 20)

**Status:** COMPLETE

## Purpose

GitHub Actions runs lint, typecheck, tests, and container image builds on every PR/push (FR-O4). Deploy is a documented stub until Phase 22.

## Workflows

| Workflow | File | Triggers | Role |
|---|---|---|---|
| **CI** | `.github/workflows/ci.yml` | push `main`/`master`, PRs, manual | Required quality + image build |
| **CD** | `.github/workflows/cd.yml` | `workflow_dispatch` | Deploy hook stub (Phase 22) |
| Dependabot | `.github/dependabot.yml` | weekly/monthly | Dependency PRs |

### CI jobs

| Job | What it runs |
|---|---|
| `backend` | `ruff check`, `ruff format --check`, `mypy`, `pytest` |
| `frontend` | `npm ci`, lint, vitest, production build (includes `tsc`) |
| `databricks` | `pytest` for `databricks/tests` (`PYTHONPATH=src`) |
| `compose-validate` | `python infra/scripts/validate-compose.py` |
| `docker-build` | Build `Dockerfile.api` + `Dockerfile.frontend` (no push) |
| `security` | `pip-audit` + `npm audit` (**continue-on-error** advisory) |
| `ci-ok` | Aggregates required jobs for a single branch-protection check |

Images are built with Buildx + GHA cache; **not** pushed to a registry in Phase 20.

### CD stub

1. Open Actions → **CD (deploy hooks)** → Run workflow.  
2. Choose `dev` / `staging` / `prod`.  
3. Until Phase 22: job exits successfully when `ENABLE_CD` is unset/`false`.  
4. To activate later: set repo variable `ENABLE_CD=true` and implement deploy steps + secrets (`REGISTRY_*`, `DEPLOY_WEBHOOK_URL`).

## Local parity

```bash
# Backend
cd backend && pip install -e ".[dev]"
ruff check src tests && ruff format --check src tests && mypy src && pytest -q

# Frontend
cd frontend && npm ci && npm run lint && npm run test && npm run build

# Databricks
cd databricks && PYTHONPATH=src pytest -q

# Compose / images
python infra/scripts/validate-compose.py
docker build -f infra/docker/Dockerfile.api -t autoresolve-api:ci .
docker build -f infra/docker/Dockerfile.frontend -t autoresolve-frontend:ci .
```

## Branch protection (recommended)

Require status check **`CI gate`** (`ci-ok`) on `main` before merge.

## Out of scope

- Coverage gates / e2e — **COMPLETE** in Phase 21 (`testing-phase21.md`)
- Live registry publish + environment deploy runbooks — **COMPLETE** in Phase 22 (`deployment-phase22.md`); gated by `ENABLE_CD`
- Blocking security audits (optional later; still `continue-on-error`)

## Next

Phase 22 — Deployment. **COMPLETE** — see `deployment-phase22.md`.
