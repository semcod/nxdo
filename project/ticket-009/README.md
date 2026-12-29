# Ticket 009: Integrate opt-in intent and regression risk preview with verified provider evidence (issue 190)

- **ID**: ticket-009
- **Owner**: gemini-antigravity
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-29
- **Issue**: `semcod/nxdo#190` / `PLF-3052`

## Authorization

`SESSION_EXECUTION_AUTHORIZATION`: Owner explicitly authorized `semcod/nxdo#190` on 2026-12-29 after completing governance prerequisite PRs `#191` and `#192`.

## Goal and scope

Add `src/nxdo/intent_risk.py`, integrate opt-in advisory preview into `src/nxdo/planner.py` before `build_user_prompt`, register `nxdo.intent_risk` (L2) in `scripts/check_import_layers.py`, and add `tests/test_intent_risk.py`.

## Acceptance criteria

- [x] AC-01: Default planner is unchanged; opt-in emits bounded redacted summary and digest with zero automatic ticket/owner changes.
- [x] AC-02: Native `GitContext` and fake provider tested; raw messages, authors, paths, and secrets excluded.
- [x] AC-03: Missing path/outcome evidence stays `UNKNOWN`; future and out-of-window commits excluded; malformed object IDs including 41 hex chars rejected; verified `ApiFit`/`Bottlenecks`/`Diagit`/`URG` readings enforced (`missing -> UNKNOWN`, `stale/invalid/unverified -> HOLD`); deduplication and `ACTIVE`/`DONE`/`HOLD` preservation verified.
