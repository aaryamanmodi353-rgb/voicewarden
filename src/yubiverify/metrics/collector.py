"""Simple app-scoped in-process counters and latency samples."""

import asyncio
from collections import Counter, defaultdict


class MetricsCollector:
    """Collect bounded measurements without global mutable state."""

    def __init__(self, sample_limit: int = 10000) -> None:
        """Create metric storage with a maximum latency sample count."""
        self.sample_limit = sample_limit
        self.counters: Counter[str] = Counter()
        self.latencies: dict[str, list[float]] = defaultdict(list)
        self._lock = asyncio.Lock()

    async def increment(self, name: str, amount: int = 1) -> None:
        """Increment a named counter."""
        async with self._lock:
            self.counters[name] += amount

    async def observe(self, name: str, value: float) -> None:
        """Record a bounded latency or numeric sample."""
        async with self._lock:
            samples = self.latencies[name]
            samples.append(value)
            if len(samples) > self.sample_limit:
                del samples[: len(samples) - self.sample_limit]

    async def snapshot(self) -> dict[str, object]:
        """Return a detached JSON-ready metrics snapshot."""
        async with self._lock:
            return {
                "counters": dict(self.counters),
                "samples": {key: list(values) for key, values in self.latencies.items()},
            }
