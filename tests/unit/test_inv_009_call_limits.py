"""INV-009 unit tests."""


def test_daily_attempt_and_duration_limits(generator, detect):
    """Cross-call attempt counts above the configured cap are detected."""
    call = generator.clean()
    assert "INV-009" not in detect(call, {"attempts_today": 1})
    assert "INV-009" in detect(call, {"attempts_today": 4})
