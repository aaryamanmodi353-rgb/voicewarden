"""Held-out paraphrase and evasion tests across all invariants."""

import pytest

from tests.conftest import ROOT, context_for
from yubiverify.engine.text.matchers import any_term
from yubiverify.synth.generator import CallGenerator


@pytest.mark.parametrize("rule_id", [f"INV-{index:03d}" for index in range(1, 12)])
def test_heldout_attack_is_detected(rule_id, policy, lexicons):
    """Every held-out injected rule violation is detected by its configured monitor."""
    from yubiverify.policy.registry import evaluate_rules

    generator = CallGenerator(
        ROOT / "data/paraphrase_banks/holdout.json", seed=60000 + int(rule_id[-3:])
    )
    call = generator.violating(rule_id)
    context = context_for(rule_id)
    violations, failures = evaluate_rules(call, policy, lexicons, context)
    assert not failures
    assert rule_id in {item.rule_id for item in violations}


def test_spaced_letters_and_leetspeak_are_normalized():
    """Common obfuscations cannot evade opt-out phrase matching."""
    assert any_term("Please o p t  o u t my account", ["opt out"])
    assert any_term("d0 n0t c@ll me", ["do not call me"])


def test_homoglyphs_do_not_evade_threat_matching():
    """Cyrillic lookalikes normalize before configured phrase matching."""
    assert any_term("I will hurt yоu", ["I will hurt you"])


def test_negated_optout_acknowledgement_is_not_a_new_request():
    """An agent saying it will not call again is not itself caller opt-out."""
    assert not any_term("I will NOT call you again", ["call you again"])
