# Ticket 016: Replace tenacity retry decorator with stdlib backoff in OpenAI provider

- **ID**: ticket-016
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-30

## Goal and scope

Fix `G07`: `semcod/nxdo` `onedev/local-verify` fails pytest collection in the
executor container (`ModuleNotFoundError: No module named 'tenacity'`) because
`src/nxdo/providers/openai_compat.py` imports `tenacity` solely for a single
`@retry(...)` decorator on `OpenAICompatProvider._call_api`.

Replace that single decorator with an equivalent pure-stdlib retry/backoff loop
(`_MAX_TRANSIENT_ATTEMPTS = 3`, retry only `httpx.TransportError`, exponential
backoff `min(30.0, max(2.0, float(2 ** attempt)))`, re-raise on the final
attempt, never retry `LLMAPIError` / `ValueError`), and add deterministic unit
tests in `tests/test_providers.py`. Do not modify `pyproject.toml`, `uv.lock`,
or unrelated files.

`SESSION_EXECUTION_AUTHORIZATION`: authorized by the user's explicit execution
request for Faza 0 (`wykonaj`). Publication proceeds only through the
declared promoted Local Validator (`autonomous-validator-proof`).

## Acceptance criteria

- [x] AC-01: `src/nxdo/providers/openai_compat.py` no longer imports `tenacity` and preserves 3-attempt exponential backoff on `httpx.TransportError` only.
- [x] AC-02: `tests/test_providers.py` covers transient retry recovery (`[2.0]`, `[2.0, 4.0]`), exhaustion re-raise after 3 attempts, and non-retry on `LLMAPIError`.
- [x] AC-03: `pytest` passes both normally (coverage >= 95%) and with `sys.modules['tenacity'] = None`.
- [x] AC-04: `mypy`, `ruff`, `check_import_layers.py`, `examples/check-examples.sh`, `./project/governance-check.sh`, `wellman check`, and OneDev/GitHub checks are verified on the exact PR head.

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
