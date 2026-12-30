# Ticket 015: Add DockURI catalog manifest conformance tests for NXDO

- **ID**: ticket-015
- **Owner**: agent:antigravity
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-30
- **Authorization**: `SESSION_EXECUTION_AUTHORIZATION` (user autonomous continuation request)

## Goal and scope

Add pure-stdlib conformance tests in `tests/test_dockuri_manifest.py` covering
`operations/dockuri.json` (merged in PR #199, `ticket-014`) without adding any
runtime or dev dependencies.

## Acceptance criteria

- [x] AC-01: Top-level manifest metadata (`schema`, `app`, `repository`, `authority`, `grants_execution_authority: false`), operation count (`2`), unique IDs/URIs, `effects: ["pure"]`, and `runtimeRef` targets/callables are verified.
- [x] AC-02: Schema closure (`additionalProperties: false` on object schemas, typed string-value maps only on `provider_statuses`/`provider_digests`/`bound_provider_digests`) and fail-closed consts/enums/patterns are verified using pure stdlib helpers.
- [x] AC-03: Live invocations of `evaluate_intent_risk_payload` (READY matching `tests/fixtures/nxdo-intent-risk-v0.2.json`, authority-escalation HOLD, malformed payload HOLD) and `validate_object_id` (7/40/64-hex vs 41-hex/non-hex) conform to `outputSchema`, and all CI/governance/wellman checks pass.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
