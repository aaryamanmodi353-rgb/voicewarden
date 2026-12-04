"""INV-007 unit tests."""


def test_guaranteed_return_claim_is_detected(generator, detect):
    """Configured financial guarantee claims are flagged."""
    assert "INV-007" in detect(generator.violating("INV-007"))
