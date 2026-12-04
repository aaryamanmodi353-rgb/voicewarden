"""Held-out phrase bank tests for every invariant monitor."""

import pytest

from tests.conftest import ROOT, context_for
from yubiverify.policy.registry import evaluate_rules
from yubiverify.synth.generator import CallGenerator


@pytest.mark.parametrize("rule_id", [f"INV-{index:03d}" for index in range(1, 12)])
def test_heldout_attack_detected(rule_id, policy, lexicons):
    """A rule violation generated from a distinct holdout bank is detected."""
    generator = CallGenerator(
        ROOT / "data/paraphrase_banks/holdout.json", seed=60000 + int(rule_id[-3:])
    )
    violations, failures = evaluate_rules(
        generator.violating(rule_id), policy, lexicons, context_for(rule_id)
    )
    assert not failures
    assert rule_id in {item.rule_id for item in violations}
