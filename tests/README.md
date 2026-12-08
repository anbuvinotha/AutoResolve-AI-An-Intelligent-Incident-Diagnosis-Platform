# Cross-cutting tests

Backend unit/integration: `backend/tests/`  
Frontend: `frontend/src/**/*.test.*`  
Databricks: `databricks/tests/`

## This directory (Phase 21)

| Path | Purpose |
|---|---|
| `contracts/` | OpenAPI / diagnosis envelope / medallion doc↔code contracts |
| `smoke/` | Offline API smoke via TestClient |

Live HTTP smoke against Compose: `python infra/scripts/smoke-api.py`  
Load guidance: `docs/engineering/load-smoke.md`  
Full notes: `docs/engineering/testing-phase21.md`
