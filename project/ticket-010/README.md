# Ticket 010: Qualify conflicting and missing evidence for NXDO 190 (PLF-3052)

- **ID**: ticket-010
- **Owner**: codex
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-29
- **Issue**: `semcod/nxdo#190` / `PLF-3052`

## Authorization

`SESSION_EXECUTION_AUTHORIZATION` covers continuing the evidence and deduplication
work in #190. Ticket 010 is the local delivery record for the regression found
while qualifying #193. No second backlog item or executor request is needed.

## Goal and scope

An OPEN copy of a protected item reached READY in both input orders. Conflicting
readings for a single provider let the last copy determine eligibility. Correct
these cases in the existing opt-in preview. Leave the default planner, live
backlog, provider permissions and Reactor's cross-cycle checks unchanged.

## Acceptance criteria

- [x] AC-01: Protected states and prior keys prevent duplicate proposals across the whole input, regardless of order.
- [x] AC-02: A conflict, missing evidence or expired reading blocks dependent recommendations. Fresh independent items still qualify.
- [x] AC-03: Exercise all nine original review cases and additional freshness boundaries with native GitContext, a local fake provider and a bounded advisory prompt.

## Local verification

The original path and outcome flags now require explicit positive evidence.
The optional `satisfied` field carries a caller-evaluated rule. True holds an
already satisfied recommendation. None keeps an unknown result unknown.
The default False applies to candidates without such a rule.

The 240-test suite passed locally with 97.25% coverage. Tests include 256
provider combinations and both orders of each protected-state collision.
Type checks, lint, formatting and import layers passed. The test data is
synthetic. Live backlog authorization and formal outcome acceptance remain
separate decisions.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 52/100 |
| Complexity | M |
| Estimated effort | 54 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
