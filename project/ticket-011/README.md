# Ticket 011: Bind observation time and repository into IntentRiskReport (#195)

- **ID**: ticket-011
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-29

## Goal and scope

Fix semcod/nxdo#195 on the producer side. `IntentRiskReport` records its
observation time and repository, and `report_digest` covers both. The Reactor
adapter in `uritime/urireactor` follows in its own ticket.

## Acceptance criteria

- [x] AC-01: Schema v0.2 carries `observed_at` and `repository`; changing either changes the digest.
- [x] AC-02: The repository comes from the Git remote. Without a usable remote the report is `HOLD`.
- [x] AC-03: Host names and credentials from the remote never reach the report or the prompt.
- [x] AC-04: Planner behaviour without `intent_risk` is unchanged.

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
| Estimated effort | 51 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
