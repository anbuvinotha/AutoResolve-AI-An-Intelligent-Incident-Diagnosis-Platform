# React Dashboard (Phase 14)

**Status:** COMPLETE

## Purpose

Operations console for browsing incidents, running async AI diagnosis (poll until terminal), viewing evidence-backed results, and capturing feedback intent (API in Phase 16).

## Routes

| Path | View |
|---|---|
| `/` | Redirect → `/incidents` |
| `/incidents` | Incident list (severity, service, env, status) |
| `/incidents/:incidentId` | Detail + diagnosis panel + feedback form |

Auth login/guards deferred to **Phase 15**.

## Behavior

1. List incidents via `GET /api/v1/incidents`
2. Open detail via `GET /api/v1/incidents/{id}`
3. **Run diagnosis** → `POST …/diagnosis` (202) with `Idempotency-Key`
4. React Query polls diagnosis until `succeeded` \| `failed`
5. Feedback form collects rating/comment locally; logs draft for Phase 16

## Stack

- React 18 + TypeScript + Vite
- React Router, TanStack Query
- Tailwind (existing ops console tokens: canvas / ink / signal)
- Lightweight UI primitives (`Button`, `Badge`, `Panel`) — Shadcn-compatible patterns without locking a full component dump

## Config

- `VITE_API_BASE_URL` (default `http://localhost:8000`)
- Vite dev proxy: `/api` and `/health` → backend

## Artifacts

| Area | Path |
|---|---|
| API client | `frontend/src/api/` |
| Incidents feature | `frontend/src/features/incidents/` |
| Diagnosis panel | `frontend/src/features/diagnosis/` |
| Feedback wiring | `frontend/src/features/feedback/` |
| Shell | `frontend/src/components/layout/AppShell.tsx` |

## Next

Phase 15 — Authentication (JWT + protected routes) — **COMPLETE**  
(`docs/engineering/auth-phase15.md`). Next: Phase 16 Feedback.
