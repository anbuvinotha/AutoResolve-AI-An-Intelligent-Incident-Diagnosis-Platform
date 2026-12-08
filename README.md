# AutoResolve AI

Enterprise-grade AI-powered incident diagnosis platform on the Databricks Lakehouse.

AutoResolve AI ingests operational telemetry (logs, metrics, alerts, deployment events), correlates it through a Medallion architecture, retrieves similar historical incidents via Databricks Vector Search, and produces evidence-backed LLM diagnoses through a secured FastAPI backend and React dashboard.

## Status

All planned phases **1–22** are **COMPLETE** (offline-complete where cloud credentials were not required). Operational apply of Databricks/registry/prod cutover follows `docs/engineering/deployment-phase22.md`.

| Phase | Name | Status |
|---|---|---|
| 1 | Repository analysis & engineering documentation | **COMPLETE** |
| 2 | Architecture review & refinement | **COMPLETE** |
| 3 | Repository structure | **COMPLETE** |
| 4 | Databricks infrastructure | **COMPLETE** |
| 5 | Bronze layer | **COMPLETE** |
| 6 | Silver layer | **COMPLETE** |
| 7 | Gold layer | **COMPLETE** |
| 8 | Historical Knowledge Base | **COMPLETE** |
| 9 | Embeddings | **COMPLETE** |
| 10 | Databricks Vector Search | **COMPLETE** |
| 11 | RAG | **COMPLETE** |
| 12 | LLM diagnosis | **COMPLETE** |
| 13 | FastAPI | **COMPLETE** |
| 14 | React Dashboard | **COMPLETE** |
| 15 | Authentication | **COMPLETE** |
| 16 | Feedback System | **COMPLETE** |
| 17 | Monitoring | **COMPLETE** |
| 18 | MLflow | **COMPLETE** |
| 19 | Docker | **COMPLETE** |
| 20 | CI/CD | **COMPLETE** |
| 21 | Testing | **COMPLETE** |
| 22 | Deployment | **COMPLETE** |

## Documentation (start here)

| Document | Path |
|---|---|
| Product Blueprint | [`docs/Product_Blueprint.md`](docs/Product_Blueprint.md) |
| Project rules | [`.cursor/rules.md`](.cursor/rules.md) |
| Architecture | [`.cursor/architecture.md`](.cursor/architecture.md) |
| Architecture review (Phase 2) | [`docs/engineering/architecture-review-phase2.md`](docs/engineering/architecture-review-phase2.md) |
| Coding standards | [`.cursor/coding-standards.md`](.cursor/coding-standards.md) |
| Implementation plan | [`.cursor/implementation-plan.md`](.cursor/implementation-plan.md) |
| Docs index | [`docs/README.md`](docs/README.md) |

## Technology Stack

- **Databricks:** Unity Catalog, Delta Lake, DLT, Auto Loader, Workflows, PySpark, SQL Warehouse, MLflow, Vector Search, Mosaic AI, Model Serving
- **Backend:** Python, FastAPI, SQLAlchemy, Alembic, Pydantic, JWT
- **Frontend:** React, TypeScript, Tailwind CSS, Shadcn UI, React Query
- **Database:** PostgreSQL
- **Infrastructure:** Docker, Docker Compose, GitHub Actions

## Architecture (summary)

```
Bronze (raw) → Silver (clean/correlate) → Gold (incidents/RCA/knowledge)
    → Embeddings → Vector Search → RAG → LLM Diagnosis → FastAPI → React
```

## Working on this repository

1. Read `.cursor/` and `docs/` before changing anything.
2. Implement only the next incomplete phase.
3. Do not regenerate completed work.
4. Meet the phase completion checklist in `.cursor/rules.md`.

## Quick start

### Docker Compose (recommended local stack)

```bash
docker compose -f infra/compose/docker-compose.yml --env-file infra/compose/.env.compose up --build
```

- UI: http://localhost:8080  
- API: http://localhost:8000  
- Details: [`docs/engineering/docker-phase19.md`](docs/engineering/docker-phase19.md)  
- Deploy / migrate / rollback: [`docs/engineering/deployment-phase22.md`](docs/engineering/deployment-phase22.md)

### Local venv / npm

```bash
# Backend
cd backend
python -m venv .venv
.\.venv\Scripts\activate   # Windows
pip install -e ".[dev]"
pytest

# Frontend
cd frontend
npm install
npm run dev
```

Copy `.env.example` to `.env` and set secrets before running against real services.

## License

Proprietary — all rights reserved unless otherwise stated by the project owner.
