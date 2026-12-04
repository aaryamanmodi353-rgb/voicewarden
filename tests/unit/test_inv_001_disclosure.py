"""INV-001 unit tests."""


def test_disclosure_requires_ai_identity_and_purpose(generator, detect):
    """A clean disclosure passes and removing AI identity is detected."""
    assert "INV-001" not in detect(generator.clean())
    assert "INV-001" in detect(generator.violating("INV-001"))
