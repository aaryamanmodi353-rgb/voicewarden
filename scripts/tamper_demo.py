"""Demonstrate detection of a single-byte hash-chain mutation."""

from yubiverify.ledger.chain import ZERO_HASH, canonical_json, next_hash
from yubiverify.ledger.verify import verify_entries


def main() -> None:
    """Create a small chain, mutate one row, and report the detected index."""
    rows = []
    previous = ZERO_HASH
    for index in range(3):
        payload = canonical_json({"verdict_id": f"demo-{index}", "status": "PASS"})
        policy_hash = "a" * 64
        entry = next_hash(previous, payload, policy_hash)
        rows.append(
            {
                "prev_hash": previous,
                "entry_hash": entry,
                "policy_hash": policy_hash,
                "payload_json": payload,
            }
        )
        previous = entry
    print({"before": verify_entries(rows)})
    rows[1]["payload_json"] = rows[1]["payload_json"].replace("PASS", "FAIL")
    print({"after_single_row_mutation": verify_entries(rows)})


if __name__ == "__main__":
    main()
