"""Statistical evaluation metrics and confidence intervals."""

import math
from collections.abc import Sequence
from typing import Any

import numpy as np


def wilson_interval(
    successes: int, total: int, z: float = 1.959963984540054
) -> tuple[float, float]:
    """Return a two-sided Wilson score interval for a binomial proportion."""
    if total <= 0:
        return (0.0, 1.0)
    p = successes / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    margin = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return max(0.0, center - margin), min(1.0, center + margin)


def classification_metrics(
    truth: Sequence[str | None], predicted: Sequence[str | None], rules: Sequence[str]
) -> dict[str, Any]:
    """Compute per-rule precision, recall, F1, and Wilson intervals."""
    result = {}
    for rule in rules:
        tp = sum(a == rule and b == rule for a, b in zip(truth, predicted, strict=True))
        fp = sum(a != rule and b == rule for a, b in zip(truth, predicted, strict=True))
        fn = sum(a == rule and b != rule for a, b in zip(truth, predicted, strict=True))
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        result[rule] = {
            "precision": precision,
            "precision_ci95": wilson_interval(tp, tp + fp),
            "recall": recall,
            "recall_ci95": wilson_interval(tp, tp + fn),
            "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
            "tp": tp,
            "fp": fp,
            "fn": fn,
        }
    return result


def expected_calibration_error(
    confidences: Sequence[float], labels: Sequence[bool], bins: int = 10
) -> float:
    """Compute equal-width expected calibration error."""
    if not confidences:
        return 0.0
    values = np.asarray(confidences, dtype=float)
    truth = np.asarray(labels, dtype=float)
    edges = np.linspace(0, 1, bins + 1)
    total = len(values)
    error = 0.0
    for index in range(bins):
        selected = (values >= edges[index]) & (
            (values < edges[index + 1]) if index < bins - 1 else (values <= edges[index + 1])
        )
        if selected.any():
            error += selected.sum() / total * abs(values[selected].mean() - truth[selected].mean())
    return float(error)


def latency_percentiles(latencies_ms: Sequence[float]) -> dict[str, float]:
    """Calculate p50/p95/p99 milliseconds from measured observations."""
    if not latencies_ms:
        return {"p50": 0.0, "p95": 0.0, "p99": 0.0}
    values = np.asarray(latencies_ms, dtype=float)
    return {
        name: float(np.percentile(values, q)) for name, q in (("p50", 50), ("p95", 95), ("p99", 99))
    }


def average_reduction_ratio(before_after: Sequence[tuple[int, int]]) -> float:
    """Average fraction of trace events removed by the shrinker."""
    ratios = [(before - after) / before for before, after in before_after if before > 0]
    return float(np.mean(ratios)) if ratios else 0.0
