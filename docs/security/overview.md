# Security Overview (Baseline)

**Status:** Phase 2 (threat model expanded)  
**Related:** `.cursor/architecture.md` §8, ADR-002, Product Blueprint NFR-1, [threat-model.md](threat-model.md)

## Principles

1. Least privilege everywhere (API roles, UC grants, service principals).
2. Secrets never committed; only `.env.example` keys without values.
3. Validate all untrusted input at API and pipeline boundaries.
4. Prefer deny-by-default on routes and warehouse access.
5. Preserve auditability for authentication and authorization-sensitive actions.

## Authentication & Authorization

- JWT access tokens for API/UI session.
- Roles: `viewer`, `engineer`, `admin`.
- Password hashing: argon2id (preferred) or bcrypt if runtime constraints require.
- Refresh token strategy: opaque refresh JWT with **server-side jti hash + rotation** (Phase 15). Frontend stores tokens in `sessionStorage` for local/dev; httpOnly cookie transport is a follow-up hardening item.

## Data Protection

- TLS in transit for deployed environments.
- PII redaction hooks before embedding/prompting where policy requires.
- Log redaction for Authorization headers and secrets.

## Databricks

- Unity Catalog ACLs per catalog/schema/table.
- Service principal for automation; no personal PATs in production jobs.
- Separate catalogs per environment (`dev` / `staging` / `prod`).

## Application Hardening

- CORS allowlists per environment.
- Rate limiting on auth and diagnosis endpoints.
- Security headers on API responses where applicable.
- Dependency vulnerability scanning in CI (Phase 20) — `pip-audit` / `npm audit` advisory job in `.github/workflows/ci.yml`; see `docs/engineering/ci-phase20.md`.

## Threat Model

Full STRIDE analysis: [threat-model.md](threat-model.md).

| Threat | Mitigation |
|---|---|
| Credential stuffing | Rate limits, lockout policy (Phase 15+) |
| JWT theft | Short TTL, HTTPS, secure storage guidance |
| Prompt injection via logs | Sanitization, retrieval isolation, output schema enforcement |
| Privilege escalation | RBAC checks server-side only |
| Data exfiltration via LLM | Scope prompts to authorized incident context; UC controls |
| Diagnosis DoS / cost blowup | Per-user/incident rate limits; worker caps (ADR-006) |
