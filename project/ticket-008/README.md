# Ticket 008: Assign check_import_layers.py to application workstream for issue 190

- **ID**: ticket-008
- **Owner**: gemini-antigravity
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-29
- **Prerequisite for**: `semcod/nxdo#190` / `PLF-3052` (does not close `#190`)

## Authorization

`SESSION_EXECUTION_AUTHORIZATION`: Owner-authorized `semcod/nxdo#190` delivery on 2026-12-29.

## Goal and scope

Add `scripts/check_import_layers.py` to `coordination.workstreams.application.ownedPaths` in `.governance/manifest.json` so `application` tickets adding new `src/nxdo/` modules can register them in the import-layer map required by CI.

## Acceptance criteria

- [x] AC-01: `scripts/check_import_layers.py` is owned by workstream `application`.
- [x] AC-02: `./project/governance-check.sh`, `wellman check`, and `pytest -q` pass.
