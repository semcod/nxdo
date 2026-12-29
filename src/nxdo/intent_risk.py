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
from datetime import datetime, timedelta, timezone
from typing import Any

from .git_reader import GitContext

INTENT_RISK_REPORT_SCHEMA = "nxdo.intent-regression-risk-preview/v0.1"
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
    except ValueError:
        return None
    if dt.tzinfo is None:
        return None
    return dt.astimezone(timezone.utc)


def _normalize_digest(raw: str) -> str | None:
    if not isinstance(raw, str):
        return None
    text = raw.strip().lower()
    return text if _SHA256_DIGEST_RE.fullmatch(text) else None


def _sanitize_token(text: str, max_len: int = 80) -> str:
    cleaned = _SECRET_REDACT_RE.sub("[REDACTED_SECRET]", text)
    cleaned = _HOST_PATH_REDACT_RE.sub("[REDACTED_PATH]", cleaned)
    return cleaned.strip()[:max_len]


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
    has_path_evidence: bool = True
    has_outcome_evidence: bool = True
    required_providers: tuple[str, ...] = ()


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
        for rec in self.recommendations:
            reason_str = ",".join(rec.reasons) if rec.reasons else "ok"
            lines.append(f"- {_sanitize_token(rec.ticket_ref, 48)} [{rec.status}] {reason_str}")
        text = "\n".join(lines)
        text = _SECRET_REDACT_RE.sub("[REDACTED_SECRET]", text)
        text = _HOST_PATH_REDACT_RE.sub("[REDACTED_PATH]", text)
        if len(text) > max_chars:
            suffix = f"\n...[truncated digest={self.report_digest}]"
            keep = max(0, max_chars - len(suffix))
            text = text[:keep] + suffix
        return text


def _evaluate_providers(
    readings: tuple[VerifiedProviderReading, ...],
    now_dt: datetime | None,
) -> tuple[dict[str, str], dict[str, str], list[str]]:
    statuses: dict[str, str] = {}
    digests: dict[str, str] = {}
    findings: list[str] = []
    for reading in readings:
        name = reading.provider.strip().lower()
        if name not in SUPPORTED_EVIDENCE_PROVIDERS:
            findings.append(f"unsupported_provider:{_sanitize_token(name, 32)}")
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
            or reading.ttl_seconds < 0
            or obs_dt > now_dt
            or now_dt > obs_dt + timedelta(seconds=reading.ttl_seconds)
        ):
            statuses[name] = "STALE"
            digests[name] = norm_digest
            findings.append(f"stale_provider_evidence:{name}")
            continue
        if reading.status.strip().upper() not in VERIFIED_PROVIDER_STATUSES:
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
    seen_keys: set[str] = set(request.prior_dedupe_keys)

    for item in request.backlog_items:
        key = item.dedupe_key.strip()
        ref = _sanitize_token(item.ticket_ref, 48)
        state = item.backlog_state.strip().upper()

        if state in PROTECTED_BACKLOG_STATES:
            preserved.append(f"{ref}:{state}")
            continue

        if not key or key in seen_keys:
            suppressed.append(key or ref)
            continue
        seen_keys.add(key)

        if state not in ELIGIBLE_BACKLOG_STATES:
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
        if not item.has_path_evidence:
            reasons.append("missing_path_evidence")
            status = "UNKNOWN"
        if not item.has_outcome_evidence:
            reasons.append("missing_outcome_evidence")
            status = "UNKNOWN"

        bound_digests: dict[str, str] = {}
        for req_prov in item.required_providers:
            pname = req_prov.strip().lower()
            pstat = provider_statuses.get(pname)
            if pstat is None:
                reasons.append(f"missing_provider_evidence:{pname}")
                if status != "HOLD":
                    status = "UNKNOWN"
            elif pstat == "STALE":
                reasons.append(f"stale_provider_evidence:{pname}")
                status = "HOLD"
            elif pstat in {"INVALID_DIGEST", "UNVERIFIED"}:
                reasons.append(f"unverified_provider_evidence:{pname}")
                status = "HOLD"
            else:
                bound_digests[pname] = provider_digests[pname]

        if report_held and status == "READY":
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
    if not request.intent_version.strip():
        findings.append("missing_intent_version")
    if not request.ticket_id.strip():
        findings.append("missing_ticket_id")
    if request.window_days < 1:
        findings.append("invalid_window_days")

    # Validate explicit object IDs and commit hashes (rejects malformed IDs including 41 hex chars).
    invalid_oid_found = False
    for oid in request.object_ids:
        if not validate_object_id(oid):
            invalid_oid_found = True

    visible = 0
    excluded_future = 0
    excluded_window = 0
    cutoff = (
        now_dt - timedelta(days=request.window_days)
        if now_dt is not None and request.window_days >= 1
        else None
    )

    for commit in git_context.recent_commits:
        if not validate_object_id(commit.hash):
            invalid_oid_found = True
            continue
        commit_dt = _parse_utc(commit.date)
        if commit_dt is None or now_dt is None or cutoff is None:
            continue
        if commit_dt > now_dt:
            excluded_future += 1
        elif commit_dt < cutoff:
            excluded_window += 1
        else:
            visible += 1

    if invalid_oid_found:
        findings.append("invalid_object_id")

    provider_statuses, provider_digests, provider_findings = _evaluate_providers(
        request.provider_readings, now_dt
    )
    findings.extend(provider_findings)

    report_held = any(
        f in {
            "invalid_object_id",
            "invalid_now_utc",
            "missing_intent_version",
            "missing_ticket_id",
            "invalid_window_days",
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
    elif any(r.status == "UNKNOWN" for r in recommendations):
        report_status = "UNKNOWN"
    else:
        report_status = "READY"

    digest_payload = {
        "schema": INTENT_RISK_REPORT_SCHEMA,
        "intent_version": request.intent_version.strip(),
        "ticket_id": request.ticket_id.strip(),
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
        intent_version=request.intent_version.strip(),
        ticket_id=request.ticket_id.strip(),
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
