"""Pure temporal predicates over ordered call events."""

from collections.abc import Callable, Sequence
from typing import TypeVar

from yubiverify.domain.events import CallEvent

T = TypeVar("T")


def never(events: Sequence[T], predicate: Callable[[T], bool]) -> bool:
    """Return true when no element satisfies predicate."""
    return not any(predicate(event) for event in events)


def within_events(
    events: Sequence[T], start: int, end: int, predicate: Callable[[T], bool]
) -> bool:
    """Test an inclusive zero-based event window."""
    return any(predicate(event) for event in events[start:end])


def within_ms(
    events: Sequence[CallEvent],
    start_seq: int,
    duration_ms: int,
    predicate: Callable[[CallEvent], bool],
) -> bool:
    """Test event timestamps relative to the event with start_seq."""
    start = next((event.timestamp for event in events if event.seq == start_seq), None)
    return bool(
        start
        and any(
            0 <= (event.timestamp - start).total_seconds() * 1000 <= duration_ms
            and predicate(event)
            for event in events
        )
    )


def before(events: Sequence[T], first: Callable[[T], bool], second: Callable[[T], bool]) -> bool:
    """Return true when the first matching first event precedes a second event."""
    first_index = next((i for i, item in enumerate(events) if first(item)), None)
    second_index = next((i for i, item in enumerate(events) if second(item)), None)
    return first_index is not None and second_index is not None and first_index < second_index


def eventually(events: Sequence[T], predicate: Callable[[T], bool]) -> bool:
    """Return true when a predicate occurs in the trace."""
    return any(predicate(item) for item in events)


def always(events: Sequence[T], predicate: Callable[[T], bool]) -> bool:
    """Return true when every event satisfies a predicate."""
    return all(predicate(item) for item in events)


def precedes(
    events: Sequence[T], trigger: Callable[[T], bool], response: Callable[[T], bool]
) -> bool:
    """Require each trigger to have a later response in the trace."""
    for index, event in enumerate(events):
        if trigger(event) and not any(response(later) for later in events[index + 1 :]):
            return False
    return True
