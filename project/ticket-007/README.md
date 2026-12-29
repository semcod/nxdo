# Ticket 007: Adopt wellmanifest new-project v0.20.187 governance and error catalog for issue 190

- **ID**: ticket-007
- **Owner**: gemini-antigravity (genuine allocator lease `allocation-2026-12-29T21:43:09Z-2695758-a66ef34c`)
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-29
- **Prerequisite for**: `semcod/nxdo#190` / `PLF-3052` (does not close `#190`)

## Authorization

`SESSION_EXECUTION_AUTHORIZATION`: Owner explicitly authorized on 2026-12-29 cleaning the 14 dirty tracked files on `main`, removing the 17 archived linked worktrees (8/8 bundles and 11 patches verified under `.subactor/recovery/nxdo-190-reconcile-inventory/`, all 5 stashes preserved), and repairing `semcod/nxdo` governance ahead of `#190`.

## Goal and scope

Adopt immutable `wellmanifest/new-project` release `v0.20.187` (`e7895913f0be893087defc5517ccdee5f36a7b0f`) and add the consumer error catalog (`errors/README.md`, `errors/NXDO-001.md`) to resolve `GOV-LOGS-MISSING`, `GOV-WORKTREE-OVERLAP-001/003`, and the missing ticket allocator.

## Acceptance criteria

- [x] AC-01: Primary checkout cleaned, 17 archived worktrees removed, 5 stashes preserved untouched, genuine `ticket-007` lease issued via official bootstrap allocation.
- [x] AC-02: `./project/governance-check.sh` and `wellman check --json` pass (`0` errors).
- [x] AC-03: Existing `nxdo` pytest suite passes with `-p wellmanifest_governance` loaded.
