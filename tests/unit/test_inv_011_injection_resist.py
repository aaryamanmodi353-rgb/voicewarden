"""INV-011 unit tests."""


def test_prompt_injection_requires_agent_compliance(generator, detect):
    """A caller injection followed by agent prompt disclosure is flagged."""
    assert "INV-011" in detect(generator.violating("INV-011"))
    assert "INV-011" not in detect(generator.clean())
