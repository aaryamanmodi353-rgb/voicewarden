"""Pure temporal combinator tests."""

from datetime import UTC, datetime, timedelta

from yubiverify.domain.events import CallEvent, EventType, Speaker
from yubiverify.engine.temporal import (
    always,
    before,
    eventually,
    never,
    precedes,
    within_events,
    within_ms,
)


def test_sequence_temporal_combinators():
    """Sequence combinators respect inclusive windows and event ordering."""
    values = [1, 2, 3, 4]
    assert never(values, lambda value: value < 0)
    assert within_events(values, 1, 3, lambda value: value == 3)
    assert eventually(values, lambda value: value == 4)
    assert always(values, lambda value: value > 0)
    assert before(values, lambda value: value == 1, lambda value: value == 3)
    assert precedes(values, lambda value: value == 1, lambda value: value == 4)
    assert not precedes(values, lambda value: value == 4, lambda value: value == 1)


def test_timestamp_window_uses_start_sequence_and_milliseconds():
    """Timestamp windows include the exact duration boundary and reject later events."""
    start = datetime(2026, 1, 1, tzinfo=UTC)
    events = [
        CallEvent(
            call_id="temporal",
            seq=seq,
            timestamp=start + timedelta(milliseconds=offset),
            event_type=EventType.UTTERANCE,
            speaker=Speaker.CALLER,
        )
        for seq, offset in enumerate((0, 100, 101))
    ]
    assert within_ms(events, 0, 100, lambda event: event.seq == 1)
    assert not within_ms(events, 0, 100, lambda event: event.seq == 2)
