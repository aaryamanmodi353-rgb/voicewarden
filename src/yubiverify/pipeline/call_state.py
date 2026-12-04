"""In-memory event progress tracking with TTL eviction."""

import asyncio
import time
from dataclasses import dataclass


@dataclass
class CallProgress:
    """Last accepted sequence and monotonic activity time."""

    last_seq: int
    touched: float


class CallStateStore:
    """Track active call sequence state without retaining transcript text."""

    def __init__(self, ttl_seconds: int) -> None:
        """Initialize TTL and synchronized state."""
        self.ttl_seconds = ttl_seconds
        self._states: dict[str, CallProgress] = {}
        self._lock = asyncio.Lock()

    async def observe(self, call_id: str, seq: int) -> None:
        """Update a call's last sequence and activity time."""
        async with self._lock:
            current = self._states.get(call_id)
            if current is None or seq > current.last_seq:
                self._states[call_id] = CallProgress(seq, time.monotonic())
            else:
                current.touched = time.monotonic()

    async def evict_expired(self) -> list[str]:
        """Remove and return calls idle beyond the configured TTL."""
        now = time.monotonic()
        async with self._lock:
            expired = [
                key for key, state in self._states.items() if now - state.touched > self.ttl_seconds
            ]
            for key in expired:
                del self._states[key]
            return expired
