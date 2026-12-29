"""Pin the report that downstream readers use as their contract fixture.

``uritime/urireactor`` keeps a byte-identical copy of the vector and feeds it to
its adapter. If this test fails, the report contract changed: raise the schema
version, regenerate the vector and update that copy too.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from nxdo.git_reader import GitContext
from nxdo.intent_risk import (
    BacklogItemMetadata,
    IntentRiskRequest,
    VerifiedProviderReading,
    build_intent_risk_preview,
)

VECTOR = Path(__file__).parent / "fixtures" / "nxdo-intent-risk-v0.2.json"


def native_report() -> dict[str, object]:
    context = GitContext(Path("."), "main", "https://github.com/semcod/demo.git", [], [], [])
    digest = "sha256:" + "1" * 64
    items = (
        BacklogItemMetadata("demo:1", "DEMO-1", "OPEN", True, True, ("urg",)),
        BacklogItemMetadata("demo:2", "DEMO-2", "ACTIVE", True, True, ("urg",)),
    )
    request = IntentRiskRequest(
        "intent/v1",
        "DEMO-0",
        "2026-12-29T22:00:00Z",
        provider_readings=(VerifiedProviderReading("urg", digest, "PASS", "2026-12-29T21:58:00Z"),),
        backlog_items=items,
    )
    return asdict(build_intent_risk_preview(context, request))


def test_native_report_matches_the_shared_vector() -> None:
    assert json.loads(json.dumps(native_report())) == json.loads(VECTOR.read_text(encoding="utf-8"))
