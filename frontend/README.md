# Frontend (React + TypeScript)

Operations dashboard for AutoResolve AI.

**Implementation status:** Phase 3 structural scaffold. Feature UI lands in Phase 14; auth wiring in Phase 15.

## Stack

- React + TypeScript (strict)
- Vite
- Tailwind CSS
- Shadcn UI (components added under `src/components/ui` as features land)
- React Query

## Layout

```
src/
  features/     # auth, incidents, diagnosis, feedback, admin
  components/   # shared + ui primitives
  hooks/
  lib/          # api client, utils
  types/
```

## Local setup

```bash
cd frontend
npm install
npm run dev
npm run lint
npm run test
npm run build
```

API base URL is read from `VITE_API_BASE_URL` (see root `.env.example`).
