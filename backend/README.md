# Backend (FastAPI)

Clean Architecture application package for AutoResolve AI.

**Implementation status:** Phase 3 structural scaffold. Business APIs land in Phase 13+; auth in Phase 15.

## Layout

```
src/autoresolve/
  api/             # FastAPI routers, HTTP schemas, dependencies
  application/     # Use cases / services
  domain/          # Entities, ports, exceptions
  infrastructure/  # DB, Databricks, vector, LLM, MLflow adapters
  core/            # Config, logging, security helpers
alembic/           # Migrations (populated when models land)
tests/             # Unit + integration
```

## Tooling

- Python 3.11+
- Package manager: `pip` + `pyproject.toml`
- Lint/format: `ruff`
- Types: `mypy`
- Tests: `pytest`

## Local setup (scaffold)

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
ruff check src tests
mypy src
```

Running the API process is introduced when Phase 13 wires the application factory to real routers.
