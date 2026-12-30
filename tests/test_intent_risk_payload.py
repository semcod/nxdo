"""Tests for the pure JSON-dict intent risk payload entrypoint."""

from __future__ import annotations

import json
from pathlib import Path

from nxdo.intent_risk_payload import evaluate_intent_risk_payload

VECTOR = Path(__file__).parent / "fixtures" / "nxdo-intent-risk-v0.2.json"
VALID_DIGEST = "sha256:" + "1" * 64


def _assert_hold(report: dict[str, object], expected_finding: str) -> None:
    assert report["report_status"] == "HOLD"
    assert report["findings"] == [expected_finding]
    assert report["authority"] == "advisory_only"
    assert report["mutates_tickets"] is False
    assert report["mutates_owners"] is False
    digest = report["report_digest"]
    assert isinstance(digest, str) and digest.startswith("sha256:") and len(digest) == 71


def test_payload_matches_shared_vector_exactly() -> None:
    payload = {
        "git_context": {
            "branch": "main",
            "remote_url": "https://github.com/semcod/demo.git",
            "recent_commits": [],
        },
        "intent_version": "intent/v1",
        "ticket_id": "DEMO-0",
        "now_utc": "2026-12-29T22:00:00Z",
        "provider_readings": [
            {
                "provider": "urg",
                "digest": VALID_DIGEST,
                "status": "PASS",
                "observed_at": "2026-12-29T21:58:00Z",
            }
        ],
        "backlog_items": [
            {
                "dedupe_key": "demo:1",
                "ticket_ref": "DEMO-1",
                "backlog_state": "OPEN",
                "has_path_evidence": True,
                "has_outcome_evidence": True,
                "required_providers": ["urg"],
            },
            {
                "dedupe_key": "demo:2",
                "ticket_ref": "DEMO-2",
                "backlog_state": "ACTIVE",
                "has_path_evidence": True,
                "has_outcome_evidence": True,
                "required_providers": ["urg"],
            },
        ],
    }
    assert evaluate_intent_risk_payload(payload) == json.loads(VECTOR.read_text(encoding="utf-8"))


def test_non_mapping_payload_fails_closed() -> None:
    for bad in ([], "bad", None, 123):
        _assert_hold(evaluate_intent_risk_payload(bad), "invalid_payload_structure")


def test_authority_escalation_flags_fail_closed() -> None:
    for bad in (
        {"grants_execution_authority": True},
        {"execution_allowed": True},
        {"mutates_tickets": True},
        {"mutates_owners": True},
        {"authority": "admin_grant"},
    ):
        _assert_hold(evaluate_intent_risk_payload(bad), "authority_escalation_forbidden")


def test_malformed_nested_payload_fields_fail_closed() -> None:
    bad_payloads = [
        {"window_days": True},
        {"intent_version": 42},
        {"git_context": "not-a-dict"},
        {"git_context": {"branch": 123}},
        {"git_context": {"recent_commits": "not-a-list"}},
        {"git_context": {"recent_commits": ["not-a-dict"]}},
        {"git_context": {"recent_commits": [{"hash": 123, "date": "2026-12-29T20:00:00Z"}]}},
        {
            "git_context": {
                "recent_commits": [
                    {
                        "hash": "a" * 40,
                        "date": "2026-12-29T20:00:00Z",
                        "files_changed": "not-a-list",
                    }
                ]
            }
        },
        {"provider_readings": "not-a-list"},
        {"provider_readings": ["not-a-dict"]},
        {
            "provider_readings": [
                {
                    "provider": "urg",
                    "digest": VALID_DIGEST,
                    "status": "PASS",
                    "observed_at": "2026-12-29T21:58:00Z",
                    "ttl_seconds": True,
                }
            ]
        },
        {"backlog_items": "not-a-list"},
        {"backlog_items": ["not-a-dict"]},
        {"backlog_items": [{"dedupe_key": 1, "ticket_ref": "T-1", "backlog_state": "OPEN"}]},
        {
            "backlog_items": [
                {
                    "dedupe_key": "k:1",
                    "ticket_ref": "T-1",
                    "backlog_state": "OPEN",
                    "required_providers": "urg",
                }
            ]
        },
        {"prior_dedupe_keys": "k:1"},
        {"object_ids": ["a" * 40, 123]},
    ]
    for bad in bad_payloads:
        _assert_hold(evaluate_intent_risk_payload(bad), "invalid_payload_structure")


def test_commits_filtering_prior_dedupe_and_default_git_context() -> None:
    payload = {
        "intent_version": "intent/v1",
        "ticket_id": "DEMO-10",
        "now_utc": "2026-12-29T22:00:00Z",
        "git_context": {
            "remote_url": "https://github.com/semcod/demo.git",
            "recent_commits": [
                {
                    "hash": "a" * 40,
                    "author": "dev",
                    "date": "2026-12-29T21:00:00Z",
                    "message": "in window",
                    "files_changed": ["src/a.py"],
                },
                {
                    "hash": "b" * 40,
                    "author": "dev",
                    "date": "2026-12-30T21:00:00Z",
                    "message": "future",
                    "files_changed": ["src/b.py"],
                },
            ],
        },
        "provider_readings": [
            {
                "provider": "urg",
                "digest": VALID_DIGEST,
                "status": "PASS",
                "observed_at": "2026-12-29T21:58:00Z",
            }
        ],
        "backlog_items": [
            {
                "dedupe_key": "demo:dup",
                "ticket_ref": "DEMO-DUP",
                "backlog_state": "OPEN",
                "has_path_evidence": True,
                "has_outcome_evidence": True,
                "required_providers": ["urg"],
                "satisfied": None,
            }
        ],
        "prior_dedupe_keys": ["demo:dup"],
        "object_ids": ["c" * 40],
    }
    report = evaluate_intent_risk_payload(payload)
    assert report["visible_commit_count"] == 1
    assert report["excluded_future_commits"] == 1
    assert report["suppressed_duplicates"] == ["demo:dup"]
    assert report["authority"] == "advisory_only"

    default_ctx = evaluate_intent_risk_payload(
        {"intent_version": "intent/v1", "ticket_id": "DEMO-11", "now_utc": "2026-12-29T22:00:00Z"}
    )
    assert default_ctx["report_status"] == "HOLD"
    assert "unknown_repository" in default_ctx["findings"]
