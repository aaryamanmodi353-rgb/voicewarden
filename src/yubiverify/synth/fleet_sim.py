"""Poisson-arrival fleet workload simulator."""

import numpy as np


def arrival_offsets(call_rate_per_second: float, duration_seconds: int, seed: int) -> list[float]:
    """Generate sorted Poisson-process arrival offsets using exponential gaps."""
    if call_rate_per_second <= 0 or duration_seconds <= 0:
        return []
    rng = np.random.default_rng(seed)
    gaps = rng.exponential(
        1.0 / call_rate_per_second, int(call_rate_per_second * duration_seconds * 1.5) + 100
    )
    offsets = np.cumsum(gaps)
    return [float(value) for value in offsets[offsets < duration_seconds]]


def fleet_assignments(count: int, agents: int, campaigns: int, seed: int) -> list[tuple[int, int]]:
    """Assign each generated call to a deterministic agent/campaign pair."""
    rng = np.random.default_rng(seed)
    return [
        (int(agent), int(campaign))
        for agent, campaign in zip(
            rng.integers(0, agents, count), rng.integers(0, campaigns, count), strict=True
        )
    ]
