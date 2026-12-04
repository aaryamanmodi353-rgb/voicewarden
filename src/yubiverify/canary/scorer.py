"""Per-rule canary recall and Wilson confidence intervals."""

from collections import defaultdict, deque
from typing import Any

from yubiverify.metrics.stats import wilson_interval


class CanaryScorer:
    """Keep a bounded sliding window of expected/detected rule outcomes."""

    def __init__(self, window: int = 500) -> None:
        """Initialize the maximum retained canary samples."""
        self.results: deque[tuple[str, str | None]] = deque(maxlen=window)

    def record(self, expected_rule: str, detected_rule: str | None) -> None:
        """Record detector output without retaining the HMAC marker."""
        self.results.append((expected_rule, detected_rule))

    def summary(self) -> dict[str, Any]:
        """Calculate per-rule recall and 95% Wilson intervals."""
        grouped: dict[str, list[bool]] = defaultdict(list)
        for expected, detected in self.results:
            grouped[expected].append(detected == expected)
        return {
            rule: {
                "recall": sum(values) / len(values),
                "correct": sum(values),
                "total": len(values),
                "ci95": wilson_interval(sum(values), len(values)),
            }
            for rule, values in sorted(grouped.items())
        }
