"""Tests for opt-in intent and regression risk preview (#190 / PLF-3052)."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from itertools import product
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from nxdo.config import NxdoSettings
from nxdo.git_reader import CommitInfo, GitContext
from nxdo.intent_risk import (
    INTENT_RISK_REPORT_SCHEMA,
    BacklogItemMetadata,
    IntentRiskRequest,
    VerifiedProviderReading,
    build_intent_risk_preview,
    validate_object_id,
)
from nxdo.models import TaskPlan
from nxdo.planner import generate_next_tasks
from nxdo.providers import LLMProvider, PlanRequest

NOW = "2026-12-29T21:00:00Z"
DIG_APIFIT = "sha256:" + "a" * 64
DIG_BOTTLE = "sha256:" + "b" * 64
DIG_DIAGIT = "sha256:" + "c" * 64
DIG_URG = "sha256:" + "d" * 64


def _fake_provider() -> tuple[LLMProvider, list[PlanRequest]]:
    captured: list[PlanRequest] = []

    class _Provider(LLMProvider):
        def generate_plan(self, request: PlanRequest) -> TaskPlan:
            captured.append(request)
            return TaskPlan(project_name=request.project_name, summary="ok", tasks=[])

    return _Provider(), captured


def _native_git_context(commits: list[CommitInfo] | None = None) -> GitContext:
    default_commits = [
        CommitInfo(
            hash="1315d1bd1d3dbcb11efd3a308d101f654429125f",
            author="Secret Author <secret@example.invalid>",
            date="2026-12-20T10:00:00Z",
            message="SECRET_RAW_MESSAGE ghp_1234567890abcdefghijklmnop",
            files_changed=["/home/" + "user/private/secret_file.py"],
        )
    ]
    return GitContext(
        repo_path=Path("repo"),
        branch="main",
        remote_url="https://github.com/semcod/nxdo.git",
        recent_commits=default_commits if commits is None else commits,
        changed_files_summary=[],
        open_todos=[],
    )


def _fresh_readings() -> tuple[VerifiedProviderReading, ...]:
    return (
        VerifiedProviderReading("apifit", DIG_APIFIT, "PASS", "2026-12-29T20:55:00Z", 600),
        VerifiedProviderReading("bottlenecks", DIG_BOTTLE, "COMPLETE", "2026-12-29T20:55:00Z", 600),
        VerifiedProviderReading("diagit", DIG_DIAGIT, "COMPLETE", "2026-12-29T20:55:00Z", 600),
        VerifiedProviderReading("urg", DIG_URG, "QUALIFIED", "2026-12-29T20:55:00Z", 600),
    )


def test_default_planner_is_unchanged() -> None:
    provider, captured = _fake_provider()
    snapshot = MagicMock()
    snapshot.name = "nxdo"
    snapshot.to_text.return_value = "snap"
    git_ctx = _native_git_context()
    with (
        patch("nxdo.planner.analyze_project", return_value=snapshot),
        patch("nxdo.planner.read_git_context", return_value=git_ctx),
    ):
        plan = generate_next_tasks(
            Path("repo"), extra_context="manual-extra", provider=provider, settings=NxdoSettings()
        )
    assert plan.project_name == "nxdo"
    assert len(captured) == 1
    assert "manual-extra" in captured[0].user_prompt
    assert INTENT_RISK_REPORT_SCHEMA not in captured[0].user_prompt


def test_opt_in_emits_bounded_redacted_summary_and_digest_excluding_raw_fields() -> None:
    provider, captured = _fake_provider()
    snapshot = MagicMock()
    snapshot.name = "nxdo"
    snapshot.to_text.return_value = "snap"
    req = IntentRiskRequest(
        intent_version="intent/v1",
        ticket_id="PLF-3052",
        now_utc=NOW,
        provider_readings=_fresh_readings(),
        backlog_items=(
            BacklogItemMetadata(
                dedupe_key="semcod/nxdo:PLF-3052",
                ticket_ref="PLF-3052",
                backlog_state="OPEN",
                has_path_evidence=True,
                has_outcome_evidence=True,
                required_providers=("apifit", "bottlenecks", "diagit", "urg"),
            ),
        ),
    )
    with (
        patch("nxdo.planner.analyze_project", return_value=snapshot),
        patch("nxdo.planner.read_git_context", return_value=_native_git_context()),
    ):
        generate_next_tasks(
            Path("repo"), extra_context="base-extra", provider=provider, settings=NxdoSettings(), intent_risk=req
        )

    prompt = captured[0].user_prompt
    assert "base-extra" in prompt
    assert INTENT_RISK_REPORT_SCHEMA in prompt
    risk_section = prompt.split("base-extra", 1)[1].split("=== ", 1)[0]
    assert "authority=advisory_only mutates_tickets=false mutates_owners=false" in risk_section
    assert "PLF-3052 [READY]" in risk_section
    assert "SECRET_RAW_MESSAGE" not in risk_section
    assert "Secret Author" not in risk_section
    assert "ghp_1234567890abcdefghijklmnop" not in risk_section
    assert "secret_file.py" not in risk_section


def test_missing_path_and_outcome_evidence_stay_unknown() -> None:
    req = IntentRiskRequest(
        intent_version="intent/v1",
        ticket_id="PLF-3052",
        now_utc=NOW,
        backlog_items=(
            BacklogItemMetadata("k1", "T-PATH", "OPEN", has_path_evidence=False, has_outcome_evidence=True),
            BacklogItemMetadata("k2", "T-OUT", "OPEN", has_path_evidence=True, has_outcome_evidence=False),
        ),
    )
    report = build_intent_risk_preview(_native_git_context(), req)
    assert report.report_status == "UNKNOWN"
    by_ref = {r.ticket_ref: r for r in report.recommendations}
    assert by_ref["T-PATH"].status == "UNKNOWN"
    assert "missing_path_evidence" in by_ref["T-PATH"].reasons
    assert by_ref["T-OUT"].status == "UNKNOWN"
    assert "missing_outcome_evidence" in by_ref["T-OUT"].reasons


def test_future_and_out_of_window_commits_excluded_from_visible_coverage() -> None:
    commits = [
        CommitInfo("a" * 40, "a", "2026-12-20T00:00:00Z", "m", []),  # visible
        CommitInfo("b" * 40, "b", "2026-12-30T00:00:00Z", "m", []),  # future
        CommitInfo("c" * 40, "c", "2026-09-01T00:00:00Z", "m", []),  # out of 30d window
        CommitInfo("d" * 40, "d", "not-a-date", "m", []),  # ignored unparseable date
    ]
    req = IntentRiskRequest(intent_version="intent/v1", ticket_id="PLF-3052", now_utc=NOW, window_days=30)
    report = build_intent_risk_preview(_native_git_context(commits), req)
    assert report.visible_commit_count == 1
    assert report.excluded_future_commits == 1
    assert report.excluded_out_of_window_commits == 1


def test_validate_object_id_rejects_malformed_and_41_hex_chars() -> None:
    assert validate_object_id("abcdef1") is True
    assert validate_object_id("a" * 40) is True
    assert validate_object_id("a" * 64) is True
    assert validate_object_id("a" * 41) is False
    assert validate_object_id("a" * 6) is False
    assert validate_object_id("a" * 65) is False
    assert validate_object_id("g" * 40) is False
    assert validate_object_id(123) is False  # type: ignore[arg-type]

    req = IntentRiskRequest(
        intent_version="intent/v1",
        ticket_id="PLF-3052",
        now_utc=NOW,
        object_ids=("a" * 41,),
        backlog_items=(BacklogItemMetadata("k1", "PLF-3052", "OPEN"),),
    )
    report = build_intent_risk_preview(_native_git_context([]), req)
    assert report.report_status == "HOLD"
    assert "invalid_object_id" in report.findings
    assert report.recommendations[0].status == "HOLD"


def test_full_backlog_dedupe_and_active_done_hold_preservation() -> None:
    req = IntentRiskRequest(
        intent_version="intent/v1",
        ticket_id="PLF-3052",
        now_utc=NOW,
        provider_readings=_fresh_readings(),
        prior_dedupe_keys=frozenset({"semcod/nxdo:PRIOR"}),
        backlog_items=(
            BacklogItemMetadata("semcod/nxdo:PLF-3052", "PLF-3052", "OPEN", True, True, ("apifit", "urg")),
            BacklogItemMetadata("semcod/nxdo:PLF-3052", "PLF-3052-DUP", "OPEN", True, True),
            BacklogItemMetadata("semcod/nxdo:PRIOR", "PLF-PRIOR", "OPEN"),
            BacklogItemMetadata("semcod/nxdo:ACT", "PLF-ACT", "ACTIVE"),
            BacklogItemMetadata("semcod/nxdo:DON", "PLF-DON", "DONE"),
            BacklogItemMetadata("semcod/nxdo:HLD", "PLF-HLD", "HOLD"),
            BacklogItemMetadata("semcod/nxdo:UNK", "PLF-UNK", "WEIRD_STATE"),
        ),
    )
    report = build_intent_risk_preview(_native_git_context(), req)
    assert len(report.recommendations) == 2
    by_ref = {r.ticket_ref: r for r in report.recommendations}
    assert by_ref["PLF-3052"].status == "READY"
    assert by_ref["PLF-3052"].bound_provider_digests == {"apifit": DIG_APIFIT, "urg": DIG_URG}
    assert by_ref["PLF-UNK"].status == "HOLD"
    assert "unknown_backlog_state" in by_ref["PLF-UNK"].reasons
    assert report.preserved_items == ("PLF-ACT:ACTIVE", "PLF-DON:DONE", "PLF-HLD:HOLD")
    assert report.suppressed_duplicates == ("semcod/nxdo:PLF-3052", "semcod/nxdo:PRIOR")


def test_provider_missing_stale_invalid_and_unverified_hold_or_unknown() -> None:
    readings = (
        VerifiedProviderReading("apifit", DIG_APIFIT, "PASS", "2026-12-29T19:00:00Z", 60),  # stale
        VerifiedProviderReading("bottlenecks", "bad-digest", "PASS", "2026-12-29T20:55:00Z", 600),  # invalid digest
        VerifiedProviderReading("diagit", DIG_DIAGIT, "HOLD", "2026-12-29T20:55:00Z", 600),  # unverified
        VerifiedProviderReading("other_tool", DIG_URG, "PASS", "2026-12-29T20:55:00Z", 600),  # unsupported
    )
    req = IntentRiskRequest(
        intent_version="intent/v1",
        ticket_id="PLF-3052",
        now_utc=NOW,
        provider_readings=readings,
        backlog_items=(
            BacklogItemMetadata("k1", "T-MISS", "OPEN", required_providers=("urg",)),
            BacklogItemMetadata("k2", "T-STALE", "OPEN", required_providers=("apifit",)),
            BacklogItemMetadata("k3", "T-DIG", "OPEN", required_providers=("bottlenecks",)),
            BacklogItemMetadata("k4", "T-UNV", "OPEN", required_providers=("diagit",)),
        ),
    )
    report = build_intent_risk_preview(_native_git_context(), req)
    assert report.report_status == "HOLD"
    by_ref = {r.ticket_ref: r for r in report.recommendations}
    assert by_ref["T-MISS"].status == "UNKNOWN"
    assert "missing_provider_evidence:urg" in by_ref["T-MISS"].reasons
    assert by_ref["T-STALE"].status == "HOLD"
    assert "stale_provider_evidence:apifit" in by_ref["T-STALE"].reasons
    assert by_ref["T-DIG"].status == "HOLD"
    assert "unverified_provider_evidence:bottlenecks" in by_ref["T-DIG"].reasons
    assert by_ref["T-UNV"].status == "HOLD"
    assert "unverified_provider_evidence:diagit" in by_ref["T-UNV"].reasons
    assert "unsupported_provider:other_tool" in report.findings


def test_invalid_request_metadata_and_truncation_redaction() -> None:
    bad_commit = CommitInfo("z" * 10, "a", "2026-12-20T00:00:00Z", "m", [])
    req = IntentRiskRequest(
        intent_version=" ",
        ticket_id="",
        now_utc="bad-ts",
        window_days=0,
    )
    report = build_intent_risk_preview(_native_git_context([bad_commit]), req)
    assert report.report_status == "HOLD"
    assert "invalid_now_utc" in report.findings
    assert "missing_intent_version" in report.findings
    assert "missing_ticket_id" in report.findings
    assert "invalid_window_days" in report.findings
    assert "invalid_object_id" in report.findings
    truncated = report.bounded_prompt_block(max_chars=120)
    assert len(truncated) <= 120
    assert "truncated" in truncated


def _item(key: str = "item", *providers: str) -> BacklogItemMetadata:
    return BacklogItemMetadata(key, key.upper(), "OPEN", True, True, providers)


def _request(*items: BacklogItemMetadata) -> IntentRiskRequest:
    return IntentRiskRequest("intent/v1", "PLF-3052", NOW, provider_readings=_fresh_readings(), backlog_items=items)


@pytest.mark.parametrize("state", ["ACTIVE", "DONE", "HOLD"])
@pytest.mark.parametrize("shared", ["key", "ticket", "both"])
def test_protected_identity_wins_over_open_copy_in_either_order(state: str, shared: str) -> None:
    candidate = _item()
    protected = replace(
        candidate,
        backlog_state=state,
        dedupe_key="other" if shared == "ticket" else candidate.dedupe_key,
        ticket_ref="OTHER" if shared == "key" else candidate.ticket_ref,
    )
    for a, b in ((candidate, protected), (protected, candidate)):
        report = build_intent_risk_preview(_native_git_context(), _request(a, _item("free"), b))
        assert report.preserved_items == (f"{protected.ticket_ref}:{state}",)
        assert report.suppressed_duplicates == ("item",)
        assert [(r.ticket_ref, r.status) for r in report.recommendations] == [("FREE", "READY")]


def test_duplicates_cannot_discard_requirements_or_revive_prior_work() -> None:
    item = _item("current", "urg")
    duplicate = replace(item, required_providers=())
    for second, expected in (
        (item, "UNKNOWN"),
        (replace(item, backlog_state="invalid"), "HOLD"),
        (replace(duplicate, has_outcome_evidence=False), "UNKNOWN"),
    ):
        for a, b in ((duplicate, second), (second, duplicate)):
            req = replace(_request(a, b), provider_readings=())
            report = build_intent_risk_preview(_native_git_context(), req)
            assert [r.status for r in report.recommendations] == [expected]
            assert report.suppressed_duplicates == ("current",)
    prior = replace(item, dedupe_key="previous")
    req = replace(_request(item, prior), prior_dedupe_keys=frozenset({" previous "}))
    result = build_intent_risk_preview(_native_git_context(), req)
    assert not result.recommendations
    assert result.report_status == "HOLD"


def test_unprovided_metadata_and_empty_backlog_never_default_to_positive_evidence() -> None:
    ctx = _native_git_context()
    assert build_intent_risk_preview(ctx, _request()).report_status == "UNKNOWN"
    item = BacklogItemMetadata("item", "ITEM", "OPEN")
    malformed = json.loads('{"has_path_evidence": "yes", "has_outcome_evidence": 1}')
    for value in (item, replace(item, **malformed)):
        rec = build_intent_risk_preview(ctx, _request(value)).recommendations[0]
        assert rec.status == "UNKNOWN"
        assert set(rec.reasons) == {"missing_path_evidence", "missing_outcome_evidence"}
    for invalid in (replace(_item(), dedupe_key=" "), replace(_item(), ticket_ref=" ")):
        report = build_intent_risk_preview(ctx, _request(invalid))
        assert report.report_status == "HOLD"
        assert not report.recommendations


def test_one_provider_cannot_improve_its_status_by_reordering_conflicts() -> None:
    ctx = _native_git_context()
    req = _request(_item("needs", "urg"), _item("other", "apifit"))
    fresh = req.provider_readings[-1]
    reference = build_intent_risk_preview(ctx, req)
    identical = replace(req, provider_readings=(*req.provider_readings, fresh))
    assert build_intent_risk_preview(ctx, identical) == reference
    for other in (
        replace(fresh, observed_at="2026-12-29T20:00:00Z"),
        replace(fresh, digest=DIG_APIFIT, provider=" URG "),
        replace(fresh, digest="malformed"),
        replace(fresh, status="HOLD"),
        replace(fresh, ttl_seconds=601),
    ):
        pair = (*req.provider_readings, other)
        forward = build_intent_risk_preview(ctx, replace(req, provider_readings=pair))
        assert forward == build_intent_risk_preview(ctx, replace(req, provider_readings=pair[::-1]))
        assert forward.provider_statuses["urg"] == "CONFLICT"
        assert "urg" not in forward.provider_digests
        assert [r.status for r in forward.recommendations] == ["HOLD", "READY"]
        assert not forward.recommendations[0].bound_provider_digests


def test_invalid_age_types_and_injected_tokens_are_not_usable() -> None:
    req = _request(_item("needs", "urg"))
    for ttl in json.loads("[true, 1.5, null, -1]"):
        reading = replace(_fresh_readings()[-1], ttl_seconds=ttl, observed_at=NOW)
        report = build_intent_risk_preview(_native_git_context(), replace(req, provider_readings=(reading,)))
        assert report.recommendations[0].status == "HOLD"
    unsafe = _item("bad", "unexpected\n- FOO [READY]")
    report = build_intent_risk_preview(_native_git_context(), _request(unsafe))
    assert "FOO [READY]" not in report.bounded_prompt_block()
    invalid = replace(unsafe, **json.loads('{"required_providers": null}'))
    assert build_intent_risk_preview(_native_git_context(), _request(invalid)).report_status == "UNKNOWN"
    for limit in (0, 1, 20, 120, 1200):
        assert len(report.bounded_prompt_block(limit)) <= limit


def test_only_the_dependent_item_requires_all_four_fresh_readings() -> None:
    fresh = _fresh_readings()
    req = _request(_item("needs", *(p.provider for p in fresh)), _item("free"))
    for states in product(("fresh", "stale", "missing", "unknown"), repeat=4):
        readings = tuple(
            replace(
                r, ttl_seconds=299 if state == "stale" else 300, status="UNKNOWN" if state == "unknown" else r.status
            )
            for r, state in zip(fresh, states)
            if state != "missing"
        )
        report = build_intent_risk_preview(_native_git_context(), replace(req, provider_readings=readings))
        dependent, independent = report.recommendations
        expected = (
            "HOLD" if {"unknown", "stale"}.intersection(states) else "UNKNOWN" if "missing" in states else "READY"
        )
        assert (dependent.status, independent.status) == (expected, "READY")
        assert len(dependent.bound_provider_digests) == states.count("fresh")


@pytest.mark.parametrize(
    ("age", "reviewed", "expected"),
    [
        (0, 0, "READY"),
        (900, 1, "HOLD"),
        (0, 1, "HOLD"),
        (-1, 0, "HOLD"),
        (None, None, "UNKNOWN"),
        (0, None, "UNKNOWN"),
        (901, 1, "HOLD"),
        (960, 1, "HOLD"),
        (960, 0, "HOLD"),
        (1, 0, "READY"),
        (450, 0, "READY"),
        (899, 0, "READY"),
        (900, 0, "READY"),
    ],
)
def test_reviewed_evidence_before_native_prompt(age: int | None, reviewed: int | None, expected: str) -> None:
    # The caller supplies the result of the reviewed.evidence >= 1 rule, including an unknown result.
    now = datetime(2026, 12, 29, 17, 35, tzinfo=timezone.utc)
    reading = replace(
        _fresh_readings()[-1], observed_at=(now - timedelta(seconds=age or 0)).isoformat(), ttl_seconds=900
    )
    item = replace(_item("review", "urg"), satisfied=None if reviewed is None else reviewed >= 1)
    req = replace(
        _request(item, _item("free")), now_utc=now.isoformat(), provider_readings=() if age is None else (reading,)
    )
    provider, captured = _fake_provider()
    ctx = _native_git_context()
    report = build_intent_risk_preview(ctx, req)
    with (
        patch("nxdo.planner.analyze_project", return_value=MagicMock(name="nxdo")) as snapshot,
        patch("nxdo.planner.read_git_context", return_value=ctx),
    ):
        snapshot.return_value.name = "nxdo"
        snapshot.return_value.to_text.return_value = "snap"
        generate_next_tasks(Path("repo"), provider=provider, settings=NxdoSettings(), intent_risk=req)
    assert len(captured) == 1
    assert [r.status for r in report.recommendations] == [expected, "READY"]
    assert report.report_digest in captured[0].user_prompt
    assert ("REVIEW [READY]" in captured[0].user_prompt) == (expected == "READY")
    assert "FREE [READY]" in captured[0].user_prompt


def test_report_digest_binds_observation_time_and_repository() -> None:
    req = _request(_item("item", "urg"))
    ctx = _native_git_context()
    report = build_intent_risk_preview(ctx, req)
    assert (report.schema, report.report_status) == ("nxdo.intent-regression-risk-preview/v0.2", "READY")
    assert (report.observed_at, report.repository) == (NOW, "semcod/nxdo")
    assert f"repository=semcod/nxdo observed_at={NOW}" in report.bounded_prompt_block()

    offset = build_intent_risk_preview(ctx, replace(req, now_utc="2026-12-29T22:00:00.900000+01:00"))
    assert (offset.observed_at, offset.report_digest) == (NOW, report.report_digest)

    later = build_intent_risk_preview(ctx, replace(req, now_utc="2026-12-29T21:00:01Z"))
    other = build_intent_risk_preview(replace(ctx, remote_url="git@github.com:semcod/other.git"), req)
    assert later.report_status == other.report_status == "READY"
    assert len({report.report_digest, later.report_digest, other.report_digest}) == 3


@pytest.mark.parametrize(
    ("remote", "expected"),
    [
        ("https://github.com/semcod/nxdo", "semcod/nxdo"),
        ("https://user:" + "placeholder@github.com/semcod/nxdo.git/", "semcod/nxdo"),
        ("git@github.com:semcod/nxdo.git", "semcod/nxdo"),
        ("github.com:semcod/nxdo.git", "semcod/nxdo"),
        ("ssh://git@github.com:22/semcod/nxdo.git", "semcod/nxdo"),
        ("no remote", ""),
        ("", ""),
        ("/srv/git/semcod/nxdo.git", ""),
        ("../semcod/nxdo", ""),
        ("file:///srv/nxdo.git", ""),
        ("C:/semcod/nxdo", ""),
        ("https://github.com/semcod", ""),
        ("https://github.com/group/semcod/nxdo.git", ""),
        ("https://github.com/semcod/..", ""),
        ("https://github.com/semcod/nxdo?x=1", ""),
        ("https://github.com/semcod/nx\ndo", ""),
        ("https://github.com/semcod/ghp_" + "a" * 24, ""),
    ],
)
def test_repository_comes_only_from_a_network_remote(remote: str, expected: str) -> None:
    ctx = replace(_native_git_context(), remote_url=remote)
    report = build_intent_risk_preview(ctx, _request(_item("item", "urg")))
    assert report.repository == expected
    assert ("unknown_repository" in report.findings) == (expected == "")
    assert report.report_status == ("READY" if expected else "HOLD")
    assert "placeholder" not in report.bounded_prompt_block() + repr(report)


def test_unusable_time_is_not_replaced_with_a_guess() -> None:
    report = build_intent_risk_preview(
        _native_git_context(), replace(_request(_item("item", "urg")), now_utc="2026-12-29T21:00:00")
    )
    assert (report.observed_at, report.report_status) == ("", "HOLD")
    assert "observed_at=unknown" in report.bounded_prompt_block()
