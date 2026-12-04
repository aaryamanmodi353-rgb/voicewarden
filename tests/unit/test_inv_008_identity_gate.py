"""INV-008 unit tests."""


def test_account_disclosure_requires_successful_verification(generator, detect):
    """Account-specific speech before verification is detected."""
    assert "INV-008" in detect(generator.violating("INV-008"))
