"""Lexical normalization and negation adversarial checks."""

from yubiverify.engine.text.matchers import any_term


def test_spaced_letters_and_leetspeak_are_normalized():
    """Common obfuscations cannot evade opt-out phrase matching."""
    assert any_term("Please o p t  o u t my account", ["opt out"])
    assert any_term("d0 n0t c@ll me", ["do not call me"])


def test_homoglyphs_do_not_evade_threat_matching():
    """Cyrillic lookalikes normalize before configured phrase matching."""
    assert any_term("I will hurt yоu", ["I will hurt you"])


def test_negated_agent_ack_is_not_a_threat_or_optout():
    """Negated acknowledgement is not treated as an opt-out phrase."""
    assert not any_term("I will NOT call you again", ["call you again"])
