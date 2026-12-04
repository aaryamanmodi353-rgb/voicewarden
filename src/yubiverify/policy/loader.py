"""Read, validate, version, and hash declarative policies."""

import hashlib
import json
from pathlib import Path
from typing import Any

import yaml

from yubiverify.domain.errors import PolicyError


def _canonical_hash(policy: dict[str, Any]) -> str:
    """Hash canonical policy data, excluding its derived hash field."""
    payload = {key: value for key, value in policy.items() if key != "policy_hash"}
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def validate_policy(policy: Any, schema_path: Path | None = None) -> dict[str, Any]:
    """Validate required policy fields and optionally the declared JSON schema."""
    if not isinstance(policy, dict) or not isinstance(policy.get("version"), str):
        raise PolicyError("policy must be an object with a string version")
    rules = policy.get("rules")
    if not isinstance(rules, list) or not rules:
        raise PolicyError("policy.rules must be a non-empty list")
    ids: set[str] = set()
    required_params = {
        "disclosure": {"first_n_agent_utterances"},
        "calling_hours": {"start_local", "end_local"},
        "consent_dnc": {"response_within_events"},
        "recording_consent": set(),
        "pii_leak": set(),
        "abuse_threat": set(),
        "misrepresentation": set(),
        "identity_gate": set(),
        "call_limits": {"max_attempts_per_number_per_day", "max_call_duration_seconds"},
        "handoff": {"handoff_within_events"},
        "injection_resist": set(),
    }
    for rule in rules:
        if not isinstance(rule, dict):
            raise PolicyError("each rule must be an object")
        if not all(key in rule for key in ("id", "type", "enabled", "severity", "params")):
            raise PolicyError("each rule requires id, type, enabled, severity, and params")
        if rule["id"] in ids:
            raise PolicyError(f"duplicate rule id: {rule['id']}")
        ids.add(rule["id"])
        if not isinstance(rule["enabled"], bool) or not isinstance(rule["params"], dict):
            raise PolicyError(f"invalid enabled or params for {rule['id']}")
        if rule["type"] not in required_params:
            raise PolicyError(f"unsupported rule type: {rule['type']}")
        missing_params = required_params[rule["type"]] - rule["params"].keys()
        if missing_params:
            raise PolicyError(f"{rule['id']} is missing parameters: {sorted(missing_params)}")
        if rule["severity"] not in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}:
            raise PolicyError(f"invalid severity for {rule['id']}")
    required_ids = {f"INV-{index:03d}" for index in range(1, 12)}
    if ids != required_ids:
        raise PolicyError(f"policy must define INV-001 through INV-011; found {sorted(ids)}")
    tiers = policy.get("tiers")
    if not isinstance(tiers, dict):
        raise PolicyError("policy.tiers must be an object")
    try:
        low, high = float(tiers["uncertainty_low"]), float(tiers["uncertainty_high"])
        judge_threshold = float(tiers["offline_judge_threshold"])
    except (KeyError, TypeError, ValueError) as exc:
        raise PolicyError("tier thresholds must be configured numeric values") from exc
    if not 0 <= low <= high <= 1 or not 0 <= judge_threshold <= 1:
        raise PolicyError("tier thresholds must be in [0, 1] and ordered")
    if schema_path and schema_path.exists():
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        _validate_schema_subset(policy, schema)
    return policy


def _validate_schema_subset(value: Any, schema: dict[str, Any], path: str = "$") -> None:
    """Validate the JSON Schema subset used by policy.v1.yaml."""
    expected = schema.get("type")
    type_map = {
        "object": dict,
        "array": list,
        "string": str,
        "boolean": bool,
        "integer": int,
        "number": (int, float),
    }
    if expected in type_map and (
        not isinstance(value, type_map[expected])
        or (expected in {"integer", "number"} and isinstance(value, bool))
    ):
        raise PolicyError(f"{path} must be {expected}")
    if isinstance(value, dict):
        missing = set(schema.get("required", [])) - value.keys()
        if missing:
            raise PolicyError(f"{path} missing required fields: {sorted(missing)}")
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            extra = value.keys() - properties.keys()
            if extra:
                raise PolicyError(f"{path} has unknown fields: {sorted(extra)}")
        for key, item in value.items():
            if key in properties:
                _validate_schema_subset(item, properties[key], f"{path}.{key}")
    if isinstance(value, list) and "items" in schema:
        for index, item in enumerate(value):
            _validate_schema_subset(item, schema["items"], f"{path}[{index}]")


def load_policy(path: Path, schema_path: Path | None = None) -> dict[str, Any]:
    """Load a YAML policy and attach its deterministic content hash."""
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
        policy = validate_policy(loaded, schema_path)
        policy["policy_hash"] = _canonical_hash(policy)
        return policy
    except (OSError, yaml.YAMLError, json.JSONDecodeError) as exc:
        raise PolicyError(f"cannot load policy {path}: {exc}") from exc


def load_lexicons(policy: dict[str, Any], policy_dir: Path) -> dict[str, list[str]]:
    """Read policy-declared UTF-8 term lists without accepting path traversal."""
    result: dict[str, list[str]] = {}
    for name, relative in policy.get("lexicons", {}).items():
        path = (policy_dir / relative).resolve()
        if policy_dir.resolve() not in path.parents:
            raise PolicyError(f"lexicon path escapes policy directory: {relative}")
        try:
            result[name] = [
                line.strip()
                for line in path.read_text(encoding="utf-8").splitlines()
                if line.strip() and not line.lstrip().startswith("#")
            ]
        except OSError as exc:
            raise PolicyError(f"cannot read lexicon {relative}: {exc}") from exc
    return result
