# Authentication (Phase 15)

**Status:** COMPLETE

## Purpose

JWT authentication and RBAC for API + React dashboard.

## Roles

| Role | Capabilities |
|---|---|
| `viewer` | Read incidents & diagnoses |
| `engineer` | Viewer + queue diagnosis |
| `admin` | Engineer + provision/list users |

## API

| Method | Path | Auth |
|---|---|---|
| POST | `/api/v1/auth/login` | Public |
| POST | `/api/v1/auth/refresh` | Refresh token (rotated) |
| GET | `/api/v1/auth/me` | Access JWT |
| GET/POST | `/api/v1/admin/users` | Admin |
| Incidents routes | protected | viewer+ / engineer+ for POST diagnosis |

## Token strategy

- **Access JWT** — short TTL (`JWT_ACCESS_TOKEN_EXPIRE_MINUTES`, default 30)
- **Refresh JWT** — longer TTL (`JWT_REFRESH_TOKEN_EXPIRE_DAYS`, default 7), stored hashed by `jti`, **rotated** on refresh
- Password hashing: **argon2** via passlib
- Audit events: login success/failure, refresh, admin user create

## Local seed users (memory/SQL empty DB)

| Email | Password | Role |
|---|---|---|
| `admin@autoresolve.example.com` | `ChangeMeAdmin!` | admin |
| `engineer@autoresolve.example.com` | `ChangeMeEng!` | engineer |
| `viewer@autoresolve.example.com` | `ChangeMeView!` | viewer |

Change these immediately outside local/test.

## Frontend

- `/login` page
- `RequireAuth` gate for console routes
- sessionStorage for access/refresh/user (httpOnly cookies deferred)
- API client attaches `Authorization` and auto-refreshes on 401
- Shell shows user + sign out; diagnosis button requires engineer+

## Artifacts

| Area | Path |
|---|---|
| Auth service | `backend/.../application/services/auth.py` |
| JWT/password | `backend/.../infrastructure/auth/` |
| Routes | `backend/.../api/routes/auth.py` |
| Alembic | `002_auth_tables.py` |
| UI | `frontend/src/features/auth/` |

## Next

Phase 16 — Feedback System (persist engineer feedback). **COMPLETE** — see `feedback-phase16.md`. Next: Phase 17 Monitoring.
