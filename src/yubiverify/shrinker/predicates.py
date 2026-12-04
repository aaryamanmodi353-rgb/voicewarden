"""Predicates used by trace minimization."""

from collections.abc import Callable, Sequence
from typing import TypeVar

T = TypeVar("T")
ViolationPredicate = Callable[[Sequence[T], str], bool]


def preserves_rule(events: Sequence[T], rule_id: str, evaluator: ViolationPredicate[T]) -> bool:
    """Return whether the real evaluator still reports the selected rule."""
    return evaluator(events, rule_id)
