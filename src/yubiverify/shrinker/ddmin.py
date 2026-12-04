"""Delta-debugging minimizer with 1-minimality cleanup."""

from collections.abc import Callable, Sequence
from typing import TypeVar

T = TypeVar("T")


def minimize(events: Sequence[T], still_fails: Callable[[Sequence[T]], bool]) -> list[T]:
    """Return a 1-minimal subsequence preserving the original failure."""
    current = list(events)
    if not current or not still_fails(current):
        return current
    granularity = 2
    while len(current) >= 2:
        chunk_size = (len(current) + granularity - 1) // granularity
        reduced = False
        for start in range(0, len(current), chunk_size):
            candidate = current[:start] + current[start + chunk_size :]
            if candidate and still_fails(candidate):
                current = candidate
                granularity = max(2, granularity - 1)
                reduced = True
                break
        if not reduced:
            if granularity >= len(current):
                break
            granularity = min(len(current), granularity * 2)
    changed = True
    while changed:
        changed = False
        for index in range(len(current)):
            candidate = current[:index] + current[index + 1 :]
            if candidate and still_fails(candidate):
                current = candidate
                changed = True
                break
    return current
