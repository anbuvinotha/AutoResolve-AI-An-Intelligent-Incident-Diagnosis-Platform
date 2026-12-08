# Testing (Phase 21)

**Status:** COMPLETE

## Purpose

Cross-layer test hardening: coverage gates, contract suites, SQL integration smoke, frontend component tests, and documented load/smoke procedures.

## Coverage gates

| Layer | Gate | Config |
|---|---|---|
| Backend | `--cov-fail-under=70` | `backend/pyproject.toml` `[tool.pytest]` / `[tool.coverage]` |
| Frontend | lines/functions/statements ≥ 35%, branches ≥ 20% | `frontend/vite.config.ts` + `npm run test:coverage` |
| Databricks | CI pytest (cov optional) | `.github/workflows/ci.yml` |

Real MLflow client adapter is omitted from backend coverage (optional extra).

## Suites

| Suite | Location | Notes |
|---|---|---|
| Backend unit | `backend/tests/unit/` | Memory/heuristic offline |
| Backend integration | `backend/tests/integration/` | SQL via aiosqlite (`@pytest.mark.integration`) |
| Shared fixtures | `backend/tests/conftest.py` | `make_test_settings`, `client`, `auth_headers` |
| Contracts | `tests/contracts/` | OpenAPI paths, error envelope, diagnosis fields; bronze/silver/gold doc ↔ code |
| Smoke | `tests/smoke/` | health → login → list incidents |
| Frontend unit/component | `frontend/src/**/*.test.tsx` | Login, RequireAuth, IncidentList, DiagnosisPanel |
| Live HTTP smoke | `infra/scripts/smoke-api.py` | Against Compose/uvicorn |
| Load notes | `docs/engineering/load-smoke.md` | Manual; not a CI gate |

## Local commands

```bash
# Backend (includes coverage gate)
cd backend && pip install -e ".[dev]" && pytest -q

# Root contracts + smoke (needs backend install on PYTHONPATH)
cd backend && pip install -e ".[dev]"
cd .. && pytest tests/contracts tests/smoke -q --override-ini="addopts=" 

# Frontend
cd frontend && npm ci && npm run test && npm run test:coverage

# Live smoke (API already up)
python infra/scripts/smoke-api.py
```

Root pytest should disable backend `addopts` coverage when collecting only `tests/`, or install backend and set `PYTHONPATH`.

## CI updates (Phase 21)

- Backend: `pytest` keeps coverage fail-under via pyproject `addopts`
- Frontend: `npm run test:coverage` after lint
- New job: `cross-tests` runs `tests/contracts` + `tests/smoke`
- Integration SQL test runs with the backend job

## Next

Phase 22 — Deployment. **COMPLETE** — see `deployment-phase22.md`.
