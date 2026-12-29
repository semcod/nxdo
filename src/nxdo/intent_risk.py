"""Opt-in, advisory-only intent and regression risk preview for NXDO (#190 / PLF-3052).

This module consumes native ``GitContext`` plus explicit, sanitized metadata
and verified evidence readings from ``ApiFit``, ``Bottlenecks``, ``Diagit``,
and ``URG``. It produces a bounded, redacted summary and deterministic SHA-256
digest suitable for inclusion before ``build_user_prompt``. It never mutates
tickets, owners, leases, or repository state.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from .git_reader import GitContext

INTENT_RISK_REPORT_SCHEMA = "nxdo.intent-regression-risk-preview/v0.2"
SUPPORTED_EVIDENCE_PROVIDERS = frozenset({"apifit", "bottlenecks", "diagit", "urg"})
PROTECTED_BACKLOG_STATES = frozenset({"ACTIVE", "DONE", "HOLD"})
ELIGIBLE_BACKLOG_STATES = frozenset({"OPEN"})
VERIFIED_PROVIDER_STATUSES = frozenset({"PASS", "VERIFIED", "QUALIFIED", "OK", "COMPLETE"})

_SHORT_OR_FULL_OID_RE = re.compile(r"^[0-9a-fA-F]+$")
_SHA256_DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
_SECRET_REDACT_RE = re.compile(
    r"(-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----|"
    r"\b(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
    r"AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9_-]{20,})\b|"
    r"Authorization:\s*Bearer\s+[A-Za-z0-9._-]{20,})",
    re.IGNORECASE,
)
# Network remotes only: a local path or file URL does not name a shared repository.
_REMOTE_PATH_RE = re.compile(
    r"^(?:(?:https?|ssh|git)://[^/\s]+/|(?:[A-Za-z0-9._-]+@)?[A-Za-z0-9.-]{2,}:(?!/))(?P<path>[^\s?#]+)$"
)
_REPOSITORY_RE = re.compile(r"^[A-Za-z0-9_-][A-Za-z0-9_.-]{0,99}/[A-Za-z0-9_.-]{1,100}$")
_HOST_PATH_REDACT_RE = re.compile(r"(?:/home/[^\s\"',;]+|[A-Za-z]:\\Users\\[^\s\"',;]+)")


def validate_object_id(object_id: str) -> bool:
    """Return True only for 7..40 hex chars or exactly 64 hex chars (rejects 41 hex)."""
    if not isinstance(object_id, str):
        return False
    value = object_id.strip()
    if not value or not _SHORT_OR_FULL_OID_RE.fullmatch(value):
        return False
    length = len(value)
    return 7 <= length <= 40 or length == 64


def _parse_utc(raw: str) -> datetime | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    text = raw.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
        return dt.astimezone(timezone.utc) if dt.tzinfo is not None else None
    except (ValueError, OverflowError):
        return None


def _observation_time(moment: datetime | None) -> str:
    """Return whole-second UTC text; dropping the fraction can only make a report look older."""
    return "" if moment is None else moment.replace(microsecond=0, tzinfo=None).isoformat() + "Z"


def _repository_from_remote(remote_url: object) -> str:
    """Return ``owner/name`` from a network Git remote, or ``""``. Never returns host or credentials."""
    match = _REMOTE_PATH_RE.fullmatch(_text(remote_url))
    if match is None:
        return ""
    path = match["path"].rstrip("/").removesuffix(".git")
    if not _REPOSITORY_RE.fullmatch(path) or path.rsplit("/", 1)[1] in {".", ".."}:
        return ""
    return "" if _SECRET_REDACT_RE.search(path) else path


def _normalize_digest(raw: str) -> str | None:
    if not isinstance(raw, str):
        return None
    text = raw.strip().lower()
    return text if _SHA256_DIGEST_RE.fullmatch(text) else None


def _text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _provider_name(value: object) -> str:
    name = _text(value).lower()
    if not re.fullmatch(r"[a-z0-9._-]{1,32}", name) or _SECRET_REDACT_RE.search(name):
        return "unknown"
    return name


def _sanitize_token(text: str, max_len: int = 80) -> str:
    cleaned = _SECRET_REDACT_RE.sub("[REDACTED_SECRET]", text)
    cleaned = _HOST_PATH_REDACT_RE.sub("[REDACTED_PATH]", cleaned)
    return re.sub(r"[^a-zA-Z0-9_./:#@+-]", "_", cleaned.strip()[:max_len])


def _canonical_sha256(payload: Any) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True)
class VerifiedProviderReading:
    """Explicitly supplied evidence reading from a supported verification provider."""

    provider: str
    digest: str
    status: str
    observed_at: str
    ttl_seconds: int = 600


@dataclass(frozen=True)
class BacklogItemMetadata:
    """Sanitized backlog entry evaluated without mutating live ticket or owner state."""

    dedupe_key: str
    ticket_ref: str
    backlog_state: str
    has_path_evidence: bool = False
    has_outcome_evidence: bool = False
    required_providers: tuple[str, ...] = ()
    # Optional upstream satisfaction rule. None means a required result is unknown.
    satisfied: bool | None = False


@dataclass(frozen=True)
class IntentRiskRequest:
    """Opt-in request binding versioned intent, ticket identity, and verified evidence."""

    intent_version: str
    ticket_id: str
    now_utc: str
    window_days: int = 30
    provider_readings: tuple[VerifiedProviderReading, ...] = ()
    backlog_items: tuple[BacklogItemMetadata, ...] = ()
    prior_dedupe_keys: frozenset[str] = field(default_factory=frozenset)
    object_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class RecommendationPreview:
    """Advisory recommendation outcome for a single eligible or unknown/held item."""

    dedupe_key: str
    ticket_ref: str
    status: str
    reasons: tuple[str, ...]
    bound_provider_digests: dict[str, str]


@dataclass(frozen=True)
class IntentRiskReport:
    """Redacted, bounded advisory report with deterministic digest binding."""

    schema: str
    intent_version: str
    ticket_id: str
    # Both come from the evaluated request and Git context and are covered by report_digest.
    observed_at: str
    repository: str
    report_status: str
    findings: tuple[str, ...]
    visible_commit_count: int
    excluded_future_commits: int
    excluded_out_of_window_commits: int
    provider_statuses: dict[str, str]
    provider_digests: dict[str, str]
    recommendations: tuple[RecommendationPreview, ...]
    preserved_items: tuple[str, ...]
    suppressed_duplicates: tuple[str, ...]
    report_digest: str
    authority: str = "advisory_only"
    mutates_tickets: bool = False
    mutates_owners: bool = False

    def bounded_prompt_block(self, max_chars: int = 1200) -> str:
        """Render a strictly redacted, bounded prompt summary carrying digest binding."""
        lines = [
            f"schema={self.schema}",
            f"authority={self.authority} mutates_tickets=false mutates_owners=false",
            f"intent_version={_sanitize_token(self.intent_version, 32)} ticket_id={_sanitize_token(self.ticket_id, 48)}",
            f"repository={self.repository or 'unknown'} observed_at={self.observed_at or 'unknown'}",
            f"status={self.report_status} digest={self.report_digest}",
            (
                f"coverage visible={self.visible_commit_count} "
                f"excluded_future={self.excluded_future_commits} "
                f"excluded_out_of_window={self.excluded_out_of_window_commits}"
            ),
        ]
        if self.findings:
            lines.append("findings=" + ",".join(self.findings))
        if self.provider_statuses:
            prov_text = ",".join(f"{k}:{v}" for k, v in sorted(self.provider_statuses.items()))
            lines.append("providers=" + prov_text)
        ready = sum(1 for r in self.recommendations if r.status == "READY")
        held = sum(1 for r in self.recommendations if r.status == "HOLD")
        unknown = sum(1 for r in self.recommendations if r.status == "UNKNOWN")
        lines.append(
            f"backlog ready={ready} unknown={unknown} hold={held} "
            f"preserved={len(self.preserved_items)} suppressed={len(self.suppressed_duplicates)}"
        )
        lines.append("Consider only READY items. Skip HOLD, UNKNOWN and preserved items.")
        for rec in self.recommendations:
            reason_str = ",".join(rec.reasons) if rec.reasons else "ok"
            lines.append(f"- {_sanitize_token(rec.ticket_ref, 48)} [{rec.status}] {reason_str}")
        text = "\n".join(lines)
        text = _SECRET_REDACT_RE.sub("[REDACTED_SECRET]", text)
        text = _HOST_PATH_REDACT_RE.sub("[REDACTED_PATH]", text)
        if len(text) > max_chars:
            suffix = f"\n...[truncated digest={self.report_digest}]"
            keep = max(0, max_chars - len(suffix))
            text = (text[:keep] + suffix)[: max(0, max_chars)]
        return text


def _evaluate_providers(
    readings: tuple[VerifiedProviderReading, ...],
    now_dt: datetime | None,
) -> tuple[dict[str, str], dict[str, str], list[str]]:
    statuses: dict[str, str] = {}
    digests: dict[str, str] = {}
    findings: list[str] = []
    claims: dict[str, VerifiedProviderReading] = {}
    for reading in readings:
        name = _provider_name(reading.provider)
        if name not in SUPPORTED_EVIDENCE_PROVIDERS:
            findings.append(f"unsupported_provider:{_sanitize_token(name, 32)}")
            continue
        previous = claims.setdefault(name, reading)
        # Exact replay is harmless. No input order can resolve disagreeing evidence.
        if previous != reading or type(previous.ttl_seconds) is not type(reading.ttl_seconds):
            statuses[name] = "CONFLICT"
    for name, reading in claims.items():
        if name in statuses:
            findings.append(f"conflicting_provider_evidence:{name}")
            continue
        norm_digest = _normalize_digest(reading.digest)
        if norm_digest is None:
            statuses[name] = "INVALID_DIGEST"
            findings.append(f"invalid_provider_digest:{name}")
            continue
        obs_dt = _parse_utc(reading.observed_at)
        if (
            obs_dt is None
            or now_dt is None
            or type(reading.ttl_seconds) is not int
            or reading.ttl_seconds < 0
            or obs_dt > now_dt
            or (now_dt - obs_dt).total_seconds() > reading.ttl_seconds
        ):
            statuses[name] = "STALE"
            digests[name] = norm_digest
            findings.append(f"stale_provider_evidence:{name}")
            continue
        if _text(reading.status).upper() not in VERIFIED_PROVIDER_STATUSES:
            statuses[name] = "UNVERIFIED"
            digests[name] = norm_digest
            findings.append(f"unverified_provider_evidence:{name}")
            continue
        statuses[name] = "VERIFIED"
        digests[name] = norm_digest
    return statuses, digests, findings


def _evaluate_backlog(
    request: IntentRiskRequest,
    provider_statuses: dict[str, str],
    provider_digests: dict[str, str],
    report_held: bool,
) -> tuple[list[RecommendationPreview], list[str], list[str]]:
    recommendations: list[RecommendationPreview] = []
    preserved: list[str] = []
    suppressed: list[str] = []
    blocked_keys = {_text(key) for key in request.prior_dedupe_keys}
    groups: dict[str, list[BacklogItemMetadata]] = {}
    key_by_ticket: dict[str, str] = {}
    # Inspect the full snapshot before deciding on an OPEN copy. A second key
    # for the same ticket cannot create a second candidate or bypass a prior key.
    for item in request.backlog_items:
        key = _text(item.dedupe_key)
        ticket = _text(item.ticket_ref)
        state = _text(item.backlog_state).upper()
        if ticket:
            previous = key_by_ticket.setdefault(ticket, key)
            if previous != key:
                blocked_keys.update((previous, key))
        if state in PROTECTED_BACKLOG_STATES:
            preserved.append(f"{_sanitize_token(ticket, 48)}:{state}")
            blocked_keys.add(key)
            continue
        if not key or not ticket:
            blocked_keys.add(key)
            suppressed.append(key or _sanitize_token(ticket, 48))
            continue
        groups.setdefault(key, []).append(item)

    for key, copies in groups.items():
        if key in blocked_keys:
            suppressed.extend([key] * len(copies))
            continue
        suppressed.extend([key] * (len(copies) - 1))
        ref = _sanitize_token(min(_text(row.ticket_ref) for row in copies), 48)
        if any(_text(row.backlog_state).upper() not in ELIGIBLE_BACKLOG_STATES for row in copies):
            recommendations.append(
                RecommendationPreview(
                    dedupe_key=key,
                    ticket_ref=ref,
                    status="HOLD",
                    reasons=("unknown_backlog_state",),
                    bound_provider_digests={},
                )
            )
            continue

        reasons: list[str] = []
        status = "READY"
        if not all(row.has_path_evidence is True for row in copies):
            reasons.append("missing_path_evidence")
            status = "UNKNOWN"
        if not all(row.has_outcome_evidence is True for row in copies):
            reasons.append("missing_outcome_evidence")
            status = "UNKNOWN"
        if any(type(row.satisfied) is not bool for row in copies):
            reasons.append("unknown_satisfaction")
            status = "UNKNOWN"
        if any(row.satisfied is True for row in copies):
            reasons.append("already_satisfied")
            status = "HOLD"

        bound_digests: dict[str, str] = {}
        required = {
            _provider_name(name)
            for row in copies
            for name in (row.required_providers if isinstance(row.required_providers, (tuple, list)) else ("unknown",))
        }
        for pname in sorted(required):
            pstat = provider_statuses.get(pname)
            if pstat is None:
                reasons.append(f"missing_provider_evidence:{pname}")
                if status != "HOLD":
                    status = "UNKNOWN"
            elif pstat == "STALE":
                reasons.append(f"stale_provider_evidence:{pname}")
                status = "HOLD"
            elif pstat == "CONFLICT":
                reasons.append(f"conflicting_provider_evidence:{pname}")
                status = "HOLD"
            elif pstat != "VERIFIED":
                reasons.append(f"unverified_provider_evidence:{pname}")
                status = "HOLD"
            else:
                bound_digests[pname] = provider_digests[pname]

        if report_held:
            reasons.append("report_hold")
            status = "HOLD"

        recommendations.append(
            RecommendationPreview(
                dedupe_key=key,
                ticket_ref=ref,
                status=status,
                reasons=tuple(reasons),
                bound_provider_digests=bound_digests,
            )
        )
    return recommendations, preserved, suppressed


def build_intent_risk_preview(
    git_context: GitContext,
    request: IntentRiskRequest,
) -> IntentRiskReport:
    """Evaluate native GitContext and sanitized metadata into an advisory risk report."""
    findings: list[str] = []
    now_dt = _parse_utc(request.now_utc)
    if now_dt is None:
        findings.append("invalid_now_utc")
    observed_at = _observation_time(now_dt)
    repository = _repository_from_remote(git_context.remote_url)
    if not repository:
        findings.append("unknown_repository")
    if not _text(request.intent_version):
        findings.append("missing_intent_version")
    if not _text(request.ticket_id):
        findings.append("missing_ticket_id")
    valid_window = type(request.window_days) is int and request.window_days >= 1
    if not valid_window:
        findings.append("invalid_window_days")
    if not request.backlog_items:
        findings.append("missing_backlog")

    # Validate explicit object IDs and commit hashes (rejects malformed IDs including 41 hex chars).
    invalid_oid_found = False
    for oid in request.object_ids:
        if not validate_object_id(oid):
            invalid_oid_found = True

    visible = 0
    excluded_future = 0
    excluded_window = 0

    for commit in git_context.recent_commits:
        if not validate_object_id(commit.hash):
            invalid_oid_found = True
            continue
        commit_dt = _parse_utc(commit.date)
        if commit_dt is None or now_dt is None or not valid_window:
            continue
        if commit_dt > now_dt:
            excluded_future += 1
        elif (now_dt - commit_dt).total_seconds() > request.window_days * 86400:
            excluded_window += 1
        else:
            visible += 1

    if invalid_oid_found:
        findings.append("invalid_object_id")

    provider_statuses, provider_digests, provider_findings = _evaluate_providers(request.provider_readings, now_dt)
    findings.extend(provider_findings)

    report_held = any(
        f
        in {
            "invalid_object_id",
            "invalid_now_utc",
            "missing_intent_version",
            "missing_ticket_id",
            "invalid_window_days",
            "unknown_repository",
        }
        for f in findings
    )

    recommendations, preserved, suppressed = _evaluate_backlog(
        request, provider_statuses, provider_digests, report_held
    )

    if report_held:
        report_status = "HOLD"
    elif any(r.status == "HOLD" for r in recommendations):
        report_status = "HOLD"
    elif not request.backlog_items or any(r.status == "UNKNOWN" for r in recommendations):
        report_status = "UNKNOWN"
    elif not recommendations:
        report_status = "HOLD"
    else:
        report_status = "READY"

    digest_payload = {
        "schema": INTENT_RISK_REPORT_SCHEMA,
        "intent_version": _text(request.intent_version),
        "ticket_id": _text(request.ticket_id),
        "observed_at": observed_at,
        "repository": repository,
        "report_status": report_status,
        "findings": sorted(set(findings)),
        "visible_commit_count": visible,
        "excluded_future_commits": excluded_future,
        "excluded_out_of_window_commits": excluded_window,
        "provider_statuses": provider_statuses,
        "provider_digests": provider_digests,
        "recommendations": [
            {
                "dedupe_key": r.dedupe_key,
                "ticket_ref": r.ticket_ref,
                "status": r.status,
                "reasons": list(r.reasons),
                "bound_provider_digests": r.bound_provider_digests,
            }
            for r in recommendations
        ],
        "preserved_items": preserved,
        "suppressed_duplicates": suppressed,
    }
    report_digest = _canonical_sha256(digest_payload)

    return IntentRiskReport(
        schema=INTENT_RISK_REPORT_SCHEMA,
        intent_version=_text(request.intent_version),
        ticket_id=_text(request.ticket_id),
        observed_at=observed_at,
        repository=repository,
        report_status=report_status,
        findings=tuple(sorted(set(findings))),
        visible_commit_count=visible,
        excluded_future_commits=excluded_future,
        excluded_out_of_window_commits=excluded_window,
        provider_statuses=provider_statuses,
        provider_digests=provider_digests,
        recommendations=tuple(recommendations),
        preserved_items=tuple(preserved),
        suppressed_duplicates=tuple(suppressed),
        report_digest=report_digest,
    )
