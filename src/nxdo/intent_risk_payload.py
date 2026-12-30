"""Pure, fail-closed JSON-dict adapter for advisory intent risk previews."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .git_reader import CommitInfo, GitContext
from .intent_risk import (
    INTENT_RISK_REPORT_SCHEMA,
    BacklogItemMetadata,
    IntentRiskRequest,
    VerifiedProviderReading,
    _canonical_sha256,
    build_intent_risk_preview,
)

_AUTHORITY_ESCALATION_FLAGS = (
    "grants_execution_authority",
    "execution_allowed",
    "mutates_tickets",
    "mutates_owners",
)


def _to_json_value(value: Any) -> Any:
    if isinstance(value, (tuple, list)):
        return [_to_json_value(item) for item in value]
    if isinstance(value, dict):
        return {str(k): _to_json_value(v) for k, v in value.items()}
    return value


def _hold_report(
    finding: str,
    *,
    intent_version: str = "",
    ticket_id: str = "",
    observed_at: str = "",
    repository: str = "",
) -> dict[str, Any]:
    body: dict[str, Any] = {
        "schema": INTENT_RISK_REPORT_SCHEMA,
        "intent_version": intent_version,
        "ticket_id": ticket_id,
        "observed_at": observed_at,
        "repository": repository,
        "report_status": "HOLD",
        "findings": [finding],
        "visible_commit_count": 0,
        "excluded_future_commits": 0,
        "excluded_out_of_window_commits": 0,
        "provider_statuses": {},
        "provider_digests": {},
        "recommendations": [],
        "preserved_items": [],
        "suppressed_duplicates": [],
    }
    report_digest = _canonical_sha256(body)
    return {
        **body,
        "report_digest": report_digest,
        "authority": "advisory_only",
        "mutates_tickets": False,
        "mutates_owners": False,
    }


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _parse_str_tuple(raw: Any) -> tuple[str, ...] | None:
    if not isinstance(raw, list) or not all(isinstance(item, str) for item in raw):
        return None
    return tuple(raw)


def _parse_git_context(raw: Any) -> GitContext | None:
    if raw is None:
        return GitContext(Path("."), "main", "", [], [], [])
    if not isinstance(raw, Mapping):
        return None
    branch = raw.get("branch", "main")
    remote_url = raw.get("remote_url", "")
    commits_raw = raw.get("recent_commits", [])
    if not isinstance(branch, str) or not isinstance(remote_url, str):
        return None
    if not isinstance(commits_raw, list):
        return None
    commits: list[CommitInfo] = []
    for entry in commits_raw:
        if not isinstance(entry, Mapping):
            return None
        c_hash = entry.get("hash")
        author = entry.get("author", "")
        date = entry.get("date")
        message = entry.get("message", "")
        files_raw = entry.get("files_changed", [])
        if (
            not isinstance(c_hash, str)
            or not isinstance(author, str)
            or not isinstance(date, str)
            or not isinstance(message, str)
        ):
            return None
        files = _parse_str_tuple(files_raw)
        if files is None:
            return None
        commits.append(CommitInfo(c_hash, author, date, message, list(files)))
    return GitContext(Path("."), branch, remote_url, commits, [], [])


def _parse_provider_readings(raw: Any) -> tuple[VerifiedProviderReading, ...] | None:
    if not isinstance(raw, list):
        return None
    readings: list[VerifiedProviderReading] = []
    for entry in raw:
        if not isinstance(entry, Mapping):
            return None
        provider = entry.get("provider")
        digest = entry.get("digest")
        status = entry.get("status")
        observed_at = entry.get("observed_at")
        ttl_seconds = entry.get("ttl_seconds", 600)
        if (
            not isinstance(provider, str)
            or not isinstance(digest, str)
            or not isinstance(status, str)
            or not isinstance(observed_at, str)
            or not _is_int(ttl_seconds)
        ):
            return None
        readings.append(VerifiedProviderReading(provider, digest, status, observed_at, ttl_seconds))
    return tuple(readings)


def _parse_backlog_items(raw: Any) -> tuple[BacklogItemMetadata, ...] | None:
    if not isinstance(raw, list):
        return None
    items: list[BacklogItemMetadata] = []
    for entry in raw:
        if not isinstance(entry, Mapping):
            return None
        dedupe_key = entry.get("dedupe_key")
        ticket_ref = entry.get("ticket_ref")
        backlog_state = entry.get("backlog_state")
        has_path = entry.get("has_path_evidence", False)
        has_outcome = entry.get("has_outcome_evidence", False)
        req_prov_raw = entry.get("required_providers", [])
        satisfied = entry.get("satisfied", False)
        if (
            not isinstance(dedupe_key, str)
            or not isinstance(ticket_ref, str)
            or not isinstance(backlog_state, str)
            or not isinstance(has_path, bool)
            or not isinstance(has_outcome, bool)
            or not (satisfied is None or isinstance(satisfied, bool))
        ):
            return None
        req_prov = _parse_str_tuple(req_prov_raw)
        if req_prov is None:
            return None
        items.append(
            BacklogItemMetadata(
                dedupe_key=dedupe_key,
                ticket_ref=ticket_ref,
                backlog_state=backlog_state,
                has_path_evidence=has_path,
                has_outcome_evidence=has_outcome,
                required_providers=req_prov,
                satisfied=satisfied,
            )
        )
    return tuple(items)


def evaluate_intent_risk_payload(payload: Any) -> dict[str, Any]:
    """Evaluate a pure JSON-dict payload into an advisory intent risk report."""
    if not isinstance(payload, Mapping):
        return _hold_report("invalid_payload_structure")

    if any(payload.get(flag) is True for flag in _AUTHORITY_ESCALATION_FLAGS) or (
        "authority" in payload and payload.get("authority") != "advisory_only"
    ):
        return _hold_report("authority_escalation_forbidden")

    intent_version = payload.get("intent_version", "")
    ticket_id = payload.get("ticket_id", "")
    now_utc = payload.get("now_utc", "")
    window_days = payload.get("window_days", 30)
    if (
        not isinstance(intent_version, str)
        or not isinstance(ticket_id, str)
        or not isinstance(now_utc, str)
        or not _is_int(window_days)
    ):
        return _hold_report("invalid_payload_structure")

    git_context = _parse_git_context(payload.get("git_context"))
    readings = _parse_provider_readings(payload.get("provider_readings", []))
    backlog = _parse_backlog_items(payload.get("backlog_items", []))
    prior_keys = _parse_str_tuple(payload.get("prior_dedupe_keys", []))
    object_ids = _parse_str_tuple(payload.get("object_ids", []))
    if (
        git_context is None
        or readings is None
        or backlog is None
        or prior_keys is None
        or object_ids is None
    ):
        return _hold_report("invalid_payload_structure")

    request = IntentRiskRequest(
        intent_version=intent_version,
        ticket_id=ticket_id,
        now_utc=now_utc,
        window_days=window_days,
        provider_readings=readings,
        backlog_items=backlog,
        prior_dedupe_keys=frozenset(prior_keys),
        object_ids=object_ids,
    )
    report = build_intent_risk_preview(git_context, request)
    normalized: dict[str, Any] = _to_json_value(asdict(report))
    return normalized
