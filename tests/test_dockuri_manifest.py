"""Pure-stdlib conformance tests for operations/dockuri.json."""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from typing import Any

from nxdo.intent_risk import validate_object_id
from nxdo.intent_risk_payload import evaluate_intent_risk_payload

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = REPO_ROOT / "operations" / "dockuri.json"
VECTOR_PATH = REPO_ROOT / "tests" / "fixtures" / "nxdo-intent-risk-v0.2.json"
VALID_DIGEST = "sha256:" + "1" * 64
ALLOWED_OPEN_STRING_MAPS = frozenset(
    {"provider_statuses", "provider_digests", "bound_provider_digests"}
)


def _load_manifest() -> dict[str, Any]:
    data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def _load_callable(runtime_ref: str) -> Any:
    rel_path, attr = runtime_ref.split(":", 1)
    source = REPO_ROOT / rel_path
    assert source.is_file(), f"Missing runtimeRef file: {rel_path}"
    module_name = "nxdo." + rel_path.removeprefix("src/nxdo/").removesuffix(".py").replace("/", ".")
    spec = importlib.util.find_spec(module_name)
    assert spec is not None, f"Cannot resolve module for runtimeRef: {runtime_ref}"
    module = importlib.import_module(module_name)
    fn = getattr(module, attr, None)
    assert callable(fn), f"runtimeRef target is not callable: {runtime_ref}"
    return fn


def _assert_matches_schema(value: Any, schema: dict[str, Any], path: str = "$") -> None:
    if "const" in schema:
        expected = schema["const"]
        assert value == expected and type(value) is type(expected), (
            f"{path}: expected const {expected!r}, got {value!r}"
        )
    if "enum" in schema:
        assert any(value == item and type(value) is type(item) for item in schema["enum"]), (
            f"{path}: {value!r} not in enum {schema['enum']!r}"
        )

    schema_type = schema.get("type")
    if schema_type == "boolean":
        assert isinstance(value, bool), f"{path}: expected bool, got {type(value).__name__}"
    elif schema_type == "integer":
        assert isinstance(value, int) and not isinstance(value, bool), (
            f"{path}: expected int, got {type(value).__name__}"
        )
        if "minimum" in schema:
            assert value >= schema["minimum"], f"{path}: {value} < minimum {schema['minimum']}"
    elif schema_type == "string":
        assert isinstance(value, str), f"{path}: expected str, got {type(value).__name__}"
        if "pattern" in schema:
            assert re.search(schema["pattern"], value) is not None, (
                f"{path}: {value!r} does not match pattern {schema['pattern']!r}"
            )
    elif schema_type == "array":
        assert isinstance(value, list), f"{path}: expected list, got {type(value).__name__}"
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for idx, item in enumerate(value):
                _assert_matches_schema(item, item_schema, f"{path}[{idx}]")
    elif schema_type == "object":
        assert isinstance(value, dict), f"{path}: expected dict, got {type(value).__name__}"
        required = schema.get("required", [])
        for req in required:
            assert req in value, f"{path}: missing required key {req!r}"
        props = schema.get("properties", {})
        additional = schema.get("additionalProperties", True)
        for key, item in value.items():
            assert isinstance(key, str), f"{path}: non-string key {key!r}"
            if key in props:
                _assert_matches_schema(item, props[key], f"{path}.{key}")
            elif additional is False:
                raise AssertionError(f"{path}: unexpected key {key!r}")
            elif isinstance(additional, dict):
                _assert_matches_schema(item, additional, f"{path}.{key}")


def _assert_object_schemas_closed(schema: dict[str, Any], path: str = "$") -> None:
    if schema.get("type") == "object":
        leaf_name = path.rsplit(".", 1)[-1]
        if leaf_name in ALLOWED_OPEN_STRING_MAPS:
            assert schema.get("additionalProperties") == {"type": "string"}, (
                f"{path}: dynamic map must restrict values to string"
            )
        elif path != "$.inputSchema.payload":
            assert schema.get("additionalProperties") is False, (
                f"{path}: object schema must set additionalProperties=false"
            )
        for key, sub in schema.get("properties", {}).items():
            if isinstance(sub, dict):
                _assert_object_schemas_closed(sub, f"{path}.{key}")
    elif schema.get("type") == "array" and isinstance(schema.get("items"), dict):
        _assert_object_schemas_closed(schema["items"], f"{path}[]")


def test_dockuri_manifest_metadata_and_operations() -> None:
    manifest = _load_manifest()
    assert manifest["schema"] == "wellmanifest.dockuri/manifest/v1"
    assert manifest["app"] == "semcod-nxdo"
    assert manifest["repository"] == "https://github.com/semcod/nxdo"
    assert manifest["authority"] == "catalog_only_no_execution_grant"
    assert manifest["grants_execution_authority"] is False

    operations = manifest["operations"]
    assert isinstance(operations, list) and len(operations) == 2

    ids = [op["id"] for op in operations]
    uris = [op["uri"] for op in operations]
    assert len(set(ids)) == 2
    assert len(set(uris)) == 2
    assert set(ids) == {"evaluate_intent_risk_payload", "validate_object_id"}
    assert set(uris) == {
        "proc://semcod-nxdo/evaluate-intent-risk-payload/v1",
        "proc://semcod-nxdo/validate-object-id/v1",
    }

    for op in operations:
        assert op["effects"] == ["pure"]
        assert isinstance(op["desc"], str) and op["desc"].strip()
        assert isinstance(op["tags"], list) and op["tags"] and all(isinstance(t, str) for t in op["tags"])
        _load_callable(op["runtimeRef"])
        _assert_object_schemas_closed(op["inputSchema"], "$.inputSchema")
        _assert_object_schemas_closed(op["outputSchema"], "$.outputSchema")


def test_evaluate_intent_risk_payload_output_conformance() -> None:
    ops = {op["id"]: op for op in _load_manifest()["operations"]}
    op = ops["evaluate_intent_risk_payload"]
    in_schema = op["inputSchema"]
    out_schema = op["outputSchema"]

    assert out_schema["properties"]["authority"]["const"] == "advisory_only"
    assert out_schema["properties"]["mutates_tickets"]["const"] is False
    assert out_schema["properties"]["mutates_owners"]["const"] is False
    assert out_schema["properties"]["report_status"]["enum"] == ["READY", "HOLD", "UNKNOWN"]
    assert out_schema["properties"]["report_digest"]["pattern"] == r"^sha256:[0-9a-f]{64}$"

    ready_payload = {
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
    _assert_matches_schema({"payload": ready_payload}, in_schema)
    ready_result = evaluate_intent_risk_payload(ready_payload)
    assert ready_result == json.loads(VECTOR_PATH.read_text(encoding="utf-8"))
    _assert_matches_schema(ready_result, out_schema)

    for escalated in (
        {"grants_execution_authority": True},
        {"execution_allowed": True},
        {"mutates_tickets": True},
        {"mutates_owners": True},
        {"authority": "admin_grant"},
    ):
        hold_result = evaluate_intent_risk_payload(escalated)
        assert hold_result["report_status"] == "HOLD"
        _assert_matches_schema(hold_result, out_schema)

    for malformed in ("bad", [], None):
        hold_result = evaluate_intent_risk_payload(malformed)
        assert hold_result["report_status"] == "HOLD"
        _assert_matches_schema(hold_result, out_schema)


def test_validate_object_id_output_conformance() -> None:
    ops = {op["id"]: op for op in _load_manifest()["operations"]}
    op = ops["validate_object_id"]
    in_schema = op["inputSchema"]
    out_schema = op["outputSchema"]
    assert out_schema == {"type": "boolean"}

    for valid in ("a" * 7, "b" * 40, "c" * 64):
        _assert_matches_schema({"object_id": valid}, in_schema)
        result = validate_object_id(valid)
        assert result is True
        _assert_matches_schema(result, out_schema)

    for invalid in ("a" * 41, "zzzzzzz", "123456"):
        _assert_matches_schema({"object_id": invalid}, in_schema)
        result = validate_object_id(invalid)
        assert result is False
        _assert_matches_schema(result, out_schema)


def test_dockuri_manifest_imports_without_pydantic_settings() -> None:
    import os
    import subprocess
    import sys

    import nxdo

    assert "Priority" in dir(nxdo)
    if importlib.util.find_spec("pydantic") is not None:
        assert nxdo.Priority is nxdo.models.Priority
    try:
        _ = nxdo.nonexistent_export_name
    except AttributeError:
        pass
    else:
        raise AssertionError("Expected AttributeError for unknown attribute")

    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")}
    script = (
        "import sys; sys.modules['pydantic_settings'] = None; "
        "from nxdo.intent_risk import validate_object_id; "
        "from nxdo.intent_risk_payload import evaluate_intent_risk_payload; "
        "assert validate_object_id('a' * 7) is True; "
        "assert evaluate_intent_risk_payload('bad')['report_status'] == 'HOLD'"
    )
    proc = subprocess.run(
        [sys.executable, "-B", "-c", script],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
