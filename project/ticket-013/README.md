# Ticket 013: Add pure JSON-dict intent risk payload entrypoint

- **ID**: ticket-013
- **Owner**: agent:antigravity
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-30
- **Authorization**: `SESSION_EXECUTION_AUTHORIZATION` (user autonomous continuation request)

## Goal and scope

Add a pure, fail-closed JSON-dict advisory entrypoint
`evaluate_intent_risk_payload(payload)` in `src/nxdo/intent_risk_payload.py`
delegating to `build_intent_risk_preview` without modifying `planner.py`,
`intent_risk.py`, or `tests/fixtures/nxdo-intent-risk-v0.2.json`.

## Acceptance criteria

- [x] AC-01: Valid JSON-dict payload reproduces `tests/fixtures/nxdo-intent-risk-v0.2.json` byte-for-byte.
- [x] AC-02: Non-mapping payloads, malformed nested fields, and authority-escalation flags return fail-closed `HOLD` reports with deterministic `sha256:` digests and `mutates_tickets=False`, `mutates_owners=False`.
- [x] AC-03: Full test, coverage (>=95%), mypy, ruff, import-layer, example, and governance gates pass.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
