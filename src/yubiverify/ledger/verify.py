"""Pure hash-chain verification."""

from collections.abc import Sequence
from typing import Any

from yubiverify.ledger.chain import ZERO_HASH, next_hash


def verify_entries(entries: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Return chain validity and the first index with broken linkage or hash."""
    previous = ZERO_HASH
    for index, entry in enumerate(entries):
        if entry["prev_hash"] != previous:
            return {"valid": False, "first_broken_index": index, "entries_checked": index + 1}
        expected = next_hash(previous, entry["payload_json"], entry["policy_hash"])
        if entry["entry_hash"] != expected:
            return {"valid": False, "first_broken_index": index, "entries_checked": index + 1}
        previous = expected
    return {"valid": True, "first_broken_index": None, "entries_checked": len(entries)}
