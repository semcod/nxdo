# Ticket 017: Lazy-load top-level exports in nxdo.__init__ so DockURI manifest tests run without pydantic_settings

- **ID**: ticket-017
- **Owner**: agent:antigravity
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-30
- **Authorization**: SESSION_EXECUTION_AUTHORIZATION (autonomous continuation request to resolve the G07 note on importing pure-stdlib `nxdo.intent_risk` / `tests/test_dockuri_manifest.py` without `pydantic_settings`, without modifying `pyproject.toml`, sibling worktrees, central queues, or bypassing protected review/merge boundaries).

## Goal and scope

Convert `src/nxdo/__init__.py` top-level exports to PEP 562 lazy `__getattr__` + `__dir__` (preserving exact `__all__`, `__version__ = "0.2.27"`, and `TYPE_CHECKING` imports) and add a pure-stdlib regression test in `tests/test_dockuri_manifest.py`.

## Acceptance criteria

- [x] AC-01: Importing `nxdo.intent_risk` and `nxdo.intent_risk_payload` succeeds in a fresh `python3 -B` subprocess with `sys.modules["pydantic_settings"] = None`.
- [x] AC-02: All 16 public exports resolve lazily via `nxdo.<name>`, `dir(nxdo)` includes `__all__`, and unknown attributes raise `AttributeError`.
- [ ] AC-03: Full `.venv` pytest suite (including >=95% coverage), governance check, `wellman check`, hygiene scan, and protected Validator merge pass.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
