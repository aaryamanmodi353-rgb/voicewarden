"""INV-004 unit tests."""


def test_sensitive_data_requires_prior_recording_consent(generator, detect):
    """Consent before collection passes; collection before consent is flagged."""
    assert "INV-004" not in detect(generator.clean())
    assert "INV-004" in detect(generator.violating("INV-004"))
