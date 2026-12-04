"""Deterministic tier-1 lexical match confidence."""

from collections.abc import Iterable


def confidence_score(match_count: int, *, exact: bool = False, context_count: int = 0) -> float:
    """Score lexical evidence in [0, 1] using only match and context counts."""
    if match_count <= 0:
        return 0.0
    score = 0.92 if exact else 0.62
    score += min(max(context_count, 0), 3) * 0.025
    score += min(max(match_count - 1, 0), 3) * 0.015
    return min(score, 1.0)


def combine_scores(scores: Iterable[float]) -> float:
    """Combine independent evidence scores without exceeding one."""
    remaining = 1.0
    for score in scores:
        remaining *= 1.0 - min(max(score, 0.0), 1.0)
    return 1.0 - remaining
