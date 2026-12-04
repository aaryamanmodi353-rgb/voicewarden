"""Canonical verdict hashing for the append-only chain."""

import hashlib
import json
from typing import Any

ZERO_HASH = "0" * 64


def canonical_json(value: Any) -> str:
    """Serialize JSON deterministically for ledger hashing."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def next_hash(previous_hash: str, verdict_json: str, policy_hash: str) -> str:
    """Calculate SHA256(previous || canonical verdict || policy hash)."""
    return hashlib.sha256((previous_hash + verdict_json + policy_hash).encode("utf-8")).hexdigest()
