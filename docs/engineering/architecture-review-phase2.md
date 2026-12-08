# Phase 2 — Architecture Review Notes

**Date:** 2026-08-10  
**Status:** Complete  
**Reviewer:** Lead Enterprise Architect  

## Scope

Review Phase 1 architecture against Product Blueprint and implementation plan. Close documentation gaps required before repository structure (Phase 3): sequence flows, data lineage, SLAs/SLOs, threat model depth, and ambiguous ownership of diagnosis state.

## Findings

| ID | Gap | Severity | Resolution |
|---|---|---|---|
| F1 | No end-to-end diagnosis sequence | High | Added sequence docs + architecture §15 |
| F2 | Data lineage not explicit | High | Added `docs/engineering/data-lineage.md` + architecture §16 |
| F3 | Latency/SLA budgets only qualitative | High | Added `docs/engineering/sla-slo.md` + architecture §12 update |
| F4 | Diagnosis persistence “optional cache” ambiguous | High | **ADR-005**: Postgres SoR for diagnosis API; Gold for analytics/RCA promotion |
| F5 | Sync vs async diagnosis unclear | High | **ADR-006**: Async diagnosis with 202 + poll (sync only as explicit short-circuit for tests) |
| F6 | Incident formation rules underspecified | Medium | Architecture §4.4 correlation/incident rules |
| F7 | Feedback → Gold sync path vague | Medium | Architecture §17 closed-loop diagram |
| F8 | Threat model too shallow | Medium | `docs/security/threat-model.md` STRIDE |
| F9 | Failure / degraded modes missing | Medium | Architecture §18 |
| F10 | UC catalog naming only in data-contracts | Low | Promoted to architecture §4.0 |
| F11 | Component ports for backend adapters missing | Low | Architecture §6.1 port catalog |

## Decisions Confirmed (No Change)

- Medallion on Databricks remains analytical backbone (ADR-001).
- PostgreSQL remains OLTP SoR for auth/feedback (ADR-002).
- RAG via Vector Search + Model Serving (ADR-003).
- Clean Architecture FastAPI (ADR-004).
- Stack lock from Product Blueprint unchanged.

## Improvements Applied

1. Refined `.cursor/architecture.md` (status → Phase 2).
2. New engineering docs: lineage, sequences, SLA/SLO, this review.
3. New ADRs 005–006.
4. Expanded security threat model.
5. Updated docs index, README phase tracker, implementation plan sign-off.

## Explicit Non-Changes

- No repository application code in this phase.
- No contradiction of Product Blueprint goals/non-goals.
- No replacement of Databricks or PostgreSQL roles.

## Ready for Structure Sign-Off

Architecture is sufficiently specified for Phase 3 repository scaffolding:

- Target tree known
- Systems of record known
- Adapter ports known
- Data layer names known
- API async diagnosis contract known
- Security roles and threat mitigations known

**Sign-off:** APPROVED for Phase 3 — Repository Structure.
