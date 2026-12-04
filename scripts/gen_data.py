"""Deterministically generate the 500-call offline sample dataset."""

import json
from pathlib import Path

from yubiverify.synth.generator import CallGenerator

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    """Write 500 seeded calls with their generator-only truth labels."""
    generator = CallGenerator(ROOT / "data/paraphrase_banks/tune.json", seed=2401)
    output = ROOT / "data/sample_calls.jsonl"
    rows = generator.batch(500, clean_fraction=0.5)
    with output.open("w", encoding="utf-8", newline="\n") as stream:
        for call, label in rows:
            stream.write(
                json.dumps(
                    {"call": call.model_dump(mode="json"), "expected_rule": label},
                    separators=(",", ":"),
                    ensure_ascii=False,
                )
                + "\n"
            )
    print(f"wrote {len(rows)} calls to {output.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
