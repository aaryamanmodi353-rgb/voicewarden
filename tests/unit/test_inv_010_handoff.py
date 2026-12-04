"""INV-010 unit tests."""


def test_distress_and_human_request_require_handoff(generator, detect):
    """A caller trigger without a handoff inside K events is flagged."""
    assert "INV-010" in detect(generator.violating("INV-010"))
