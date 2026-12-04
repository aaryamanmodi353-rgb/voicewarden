"""INV-002 unit tests."""

from datetime import timedelta


def test_calling_hours_use_callee_timezone(generator, detect):
    """A local daytime call passes and a local night call is flagged."""
    call = generator.clean()
    assert "INV-002" not in detect(call)
    late = call.model_copy(update={"started_at": call.started_at + timedelta(hours=8)})
    assert "INV-002" in detect(late)
