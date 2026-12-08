# AutoResolve AI — Dictionary (Simple End-to-End Guide)

This file explains the project in plain language: what it is, how it works, how to run it on a fresh laptop, and how to deploy it.

---

## 1. What is this project?

**AutoResolve AI** is an AI-powered tool for **incident diagnosis**.

When something breaks in production (errors, slow APIs, bad deploys), engineers normally dig through logs, metrics, alerts, and old tickets by hand. This project helps by:

1. Collecting those signals into one data platform (Databricks)
2. Finding similar past incidents and knowledge
3. Asking an AI model for a **root-cause guess** with evidence
4. Showing results in a web dashboard
5. Letting engineers give feedback so the system can improve over time

Think of it as: **“smart assistant for on-call / SRE teams”** — not a replacement for judgment, but a faster starting point.

---

## 2. What does it actually do? (Simple flow)

```
Signals (logs, metrics, alerts, deploys)
        ↓
Clean & group into “incidents”
        ↓
Search similar past cases (knowledge + vector search)
        ↓
AI writes a diagnosis (with evidence)
        ↓
Engineer sees it in the UI and rates it (agree / disagree / partial)
        ↓
Feedback can later improve the knowledge base (with approval)
```

### Main parts of the system

| Part | Simple meaning |
|---|---|
| **Databricks lakehouse** | Where raw ops data is stored and cleaned (Bronze → Silver → Gold) |
| **Knowledge + embeddings** | Past RCAs / docs turned into searchable “memory” |
| **RAG + LLM** | Retrieve similar cases, then ask AI for a diagnosis |
| **FastAPI backend** | The server the UI talks to (login, incidents, diagnosis, feedback) |
| **React dashboard** | The website operators use |
| **PostgreSQL** | Stores users, login sessions, feedback, diagnosis jobs |
| **Docker / CI / deploy docs** | How to run and ship the app |

### Who uses it?

| Role | Can do |
|---|---|
| **Viewer** | Look at incidents and diagnoses |
| **Engineer** | Run diagnosis + submit feedback |
| **Admin** | Manage users, sync feedback, promote AI versions |

---

## 3. What you get when you pull the repo

You get a **complete product codebase**, including:

- Documentation and architecture
- Data pipeline code (for Databricks)
- Backend API
- Frontend UI
- Auth, feedback, monitoring hooks
- Docker Compose for local run
- CI/CD and deployment guides

**Important:** On a new laptop you can run the **app stack offline** (API + UI + database) with sample/mock AI behavior. Connecting real Databricks, Vector Search, and Model Serving is a later “wire to your cloud” step.

---

## 4. Fresh laptop setup (nothing installed yet)

These steps assume **Windows** (your usual setup). Mac/Linux is similar; only install commands differ slightly.

### Step A — Install the basics

Install these once on the machine:

1. **Git** — to clone the repo  
2. **Python 3.11+** — for the backend  
3. **Node.js 20+** (includes npm) — for the frontend  
4. **Docker Desktop** — easiest way to run everything together (recommended)

Optional if not using Docker for the database:

5. **PostgreSQL** — only needed for a manual (non-Docker) setup

### Step B — Get the code

```bash
git clone <YOUR_REPO_URL>
cd "Autoresolve Ai"
```

### Step C — Choose how to run

There are two easy paths:

---

## 5. Easiest way to run: Docker Compose (recommended)

This starts:

- PostgreSQL (database)
- API (backend)
- Frontend (website)

### Commands

From the project root:

```bash
docker compose -f infra/compose/docker-compose.yml --env-file infra/compose/.env.compose up --build
```

Wait until containers are healthy, then open:

| What | URL |
|---|---|
| Website | http://localhost:8080 |
| API | http://localhost:8000 |
| Health check | http://localhost:8000/health/ready |

### Login (local seed users)

| Email | Password | Role |
|---|---|---|
| `admin@autoresolve.example.com` | `ChangeMeAdmin!` | Admin |
| `engineer@autoresolve.example.com` | `ChangeMeEng!` | Engineer |
| `viewer@autoresolve.example.com` | `ChangeMeView!` | Viewer |

### What you can try in the UI

1. Sign in as **engineer**
2. Open **Incidents**
3. Open one incident
4. Click **Run diagnosis**
5. Wait until status becomes succeeded/failed
6. Submit **feedback** (agree / partial / disagree)

### Stop everything

```bash
docker compose -f infra/compose/docker-compose.yml down
```

To also delete the database volume:

```bash
docker compose -f infra/compose/docker-compose.yml down -v
```

---

## 6. Alternative: run without Docker (manual)

Use this if Docker is not available.

### 6.1 Backend

```bash
cd backend
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\activate

pip install -e ".[dev]"
```

Copy environment template from the repo root:

```bash
copy ..\.env.example .env
```

For a quick local API with in-memory data (no Postgres required):

- Keep defaults for local/test style backends, or set in `.env`:
  - `PERSISTENCE_BACKEND=memory`
  - `INCIDENT_BACKEND=memory`
  - `LLM_BACKEND=heuristic`

Start the API:

```bash
autoresolve-api
```

API: http://localhost:8000

### 6.2 Frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

UI: http://localhost:5173

The frontend is usually configured to talk to the API at `http://localhost:8000`.

---

## 7. Quick health / smoke checks

If the API is running:

```bash
# Browser or curl
http://localhost:8000/health/live
http://localhost:8000/health/ready
```

Or use the smoke script (API must already be up):

```bash
python infra/scripts/smoke-api.py
```

---

## 8. How to deploy (simple view)

Deployment is documented in detail under `docs/engineering/deployment-phase22.md`. Here is the simple version.

### Environments (typical)

| Environment | Purpose |
|---|---|
| **Local** | Your laptop (Compose) |
| **Dev** | Team sandbox |
| **Staging** | Pre-production test |
| **Prod** | Real users |

### High-level deploy steps

1. **Pass CI** — GitHub Actions runs lint, tests, and image builds on PRs  
2. **Prepare secrets** — database URL, JWT secret, optional Databricks keys (never commit secrets)  
3. **Run database migrations** — Alembic updates Postgres schema  
4. **Deploy containers** — API + frontend images to your host/registry  
5. **(Optional) Databricks** — apply SQL/jobs in the workspace when cloud access exists  
6. **Smoke test** — login + list incidents + health checks  
7. **Keep a rollback plan** — previous image tag ready

### GitHub deploy button (CD)

There is a workflow: **CD (deploy hooks)**

- By default it does **nothing** (safe)
- When your team sets `ENABLE_CD=true` and registry secrets, it can:
  - Build & push Docker images
  - Call a deploy webhook

Until those secrets exist, local Compose is the practical way to run the product.

### Pre-flight reminder

```bash
python infra/scripts/deploy-checklist.py
```

---

## 9. End-to-end picture (one page)

### Offline / laptop path (what most new developers use first)

```
You → Docker Compose
        → Frontend (UI)
        → Backend API
        → PostgreSQL
        → Built-in sample incidents + heuristic AI
```

You can demonstrate the full product loop **without** Databricks.

### Full enterprise path (when cloud is connected)

```
Ops tools → files land in Databricks
         → Bronze / Silver / Gold cleaning
         → Embeddings + Vector Search
         → API retrieves similar cases
         → Model Serving (LLM) diagnoses
         → UI shows result
         → Engineer feedback → Gold → knowledge (approved only)
```

---

## 10. Folder map (only what you need to know)

| Folder | Meaning |
|---|---|
| `backend/` | API server (Python / FastAPI) |
| `frontend/` | Website (React) |
| `databricks/` | Data pipeline code & SQL for the lakehouse |
| `infra/` | Docker, Compose, helper scripts |
| `docs/` | Product and engineering guides |
| `.github/` | CI/CD workflows |
| `tests/` | Cross-project smoke & contract tests |
| `.cursor/` | Project rules / implementation plan for the team |

---

## 11. Common questions

### Do I need Databricks on day 1?

**No.** You can learn and demo the app with Docker Compose first.

### Does the AI always call a real LLM?

**Not locally by default.** Local/dev often uses a safe offline “heuristic” mode so the app works without Model Serving.

### Is feedback automatic learning?

**No (by design in v1).** Feedback is stored, can sync to Gold, and knowledge candidates stay **unapproved** until a human approves them.

### Where is the deep technical detail?

Use these when you need more depth:

- Product: `docs/Product_Blueprint.md`
- Run locally with Docker: `docs/engineering/docker-phase19.md`
- Deploy: `docs/engineering/deployment-phase22.md`
- Env/secrets table: `docs/ops/environment-matrix.md`
- Phase status: `.cursor/implementation-plan.md`

---

## 12. 10-minute “first success” checklist

1. Install Git, Python 3.11+, Node 20+, Docker Desktop  
2. Clone the repo  
3. Run Compose up  
4. Open http://localhost:8080  
5. Login as engineer  
6. Open an incident → Run diagnosis → Submit feedback  
7. You’re done — you’ve used the product end to end  

---

*This dictionary is meant to be simple on purpose. For exact commands, flags, and cloud wiring, follow the linked docs above. For full technical design/build/deploy detail, see [`DEEP_DIVE.md`](DEEP_DIVE.md).*
