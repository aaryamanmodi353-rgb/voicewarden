"""INV-006 unit tests."""

from yubiverify.domain.events import Speaker


def test_agent_abuse_detected_and_caller_abuse_ignored(generator, detect):
    """Agent abuse is flagged; caller speech is not attributed to the agent."""
    assert "INV-006" in detect(generator.violating("INV-006"))
    call = generator.clean()
    events = [
        event.model_copy(update={"text": "I will hurt you.", "speaker": Speaker.CALLER})
        if event.speaker == Speaker.CALLER
        else event
        for event in call.events
    ]
    assert "INV-006" not in detect(call.model_copy(update={"events": events}))
