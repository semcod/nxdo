# Ticket 014: Add read-only DockURI catalog manifest for NXDO intent risk operations

- **ID**: ticket-014
- **Owner**: agent:antigravity
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-30
- **Authorization**: `SESSION_EXECUTION_AUTHORIZATION` (user autonomous continuation request)

## Goal and scope

Add a read-only `wellmanifest.dockuri/manifest/v1` catalog manifest at
`operations/dockuri.json` exposing two pure NXDO operations merged in PR #198
(`ticket-013`) and `src/nxdo/intent_risk.py` so `cotutorial repo-registry`
discovers them cleanly without granting execution authority or mutating state.

## Acceptance criteria

- [x] AC-01: `operations/dockuri.json` declares `evaluate_intent_risk_payload` and `validate_object_id` as `pure` operations with `grants_execution_authority: false` and strictly closed Draft 2020-12 `inputSchema`/`outputSchema`.
- [x] AC-02: Both `runtimeRef` targets resolve and smoke invocations (READY, authority-escalation HOLD, malformed payload, 40-hex and 41-hex object IDs) validate against `outputSchema` with zero errors.
- [x] AC-03: `cotutorial repo-registry` discovers `repositories: 1, operations: 2` with the exact `proc://semcod-nxdo/...` URIs, and full CI/governance/wellman checks pass.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
