"""Negation-aware phrase matcher tests."""

from yubiverify.engine.text.matchers import any_term


def test_phrase_matcher_handles_obfuscation_and_local_negation():
    """Phrase matching catches obfuscation without treating negated content as intent."""
    assert any_term("Please o p t  o u t my account", ["opt out"])
    assert any_term("I will hurt yоu", ["I will hurt you"])
    assert not any_term("I will NOT call you again", ["call you again"])
