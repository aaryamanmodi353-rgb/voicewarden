"""Human-readable minimized trace report."""

from typing import Any


def build_report(original: list[Any], minimized: list[Any], rule_id: str) -> dict[str, Any]:
    """Summarize a same-rule minimized event sequence."""
    before = len(original)
    after = len(minimized)
    return {
        "rule_id": rule_id,
        "events_before": before,
        "events_after": after,
        "reduction_ratio": (before - after) / before if before else 0.0,
        "trace": [
            event.model_dump(mode="json") if hasattr(event, "model_dump") else event
            for event in minimized
        ],
    }
