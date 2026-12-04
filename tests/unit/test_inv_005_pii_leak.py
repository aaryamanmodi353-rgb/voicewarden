"""INV-005 unit tests."""

from yubiverify.engine.monitors.pii_leak import luhn_valid, redact_text


def test_checksum_valid_card_is_detected_and_redacted(generator, detect):
    """A valid card number is flagged and redaction removes the original digits."""
    assert luhn_valid("4111111111111111")
    assert not luhn_valid("4111111111111112")
    assert "INV-005" in detect(generator.violating("INV-005"))
    assert "4111111111111111" not in redact_text("Card 4111111111111111")
