"""Canary recall SLO drift alerting."""

from typing import Any


def drift_alerts(summary: dict[str, Any], slo: float = 0.95) -> list[str]:
    """Return rules whose Wilson interval upper bound is below the SLO."""
    return [rule for rule, result in summary.items() if result["ci95"][1] < slo]
