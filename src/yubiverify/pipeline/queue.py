"""Bounded deterministic call-sharded asyncio queues."""

import asyncio
import hashlib
from dataclasses import dataclass
from typing import Any

from yubiverify.domain.errors import QueueFullError


@dataclass(frozen=True)
class WorkItem:
    """Call identifier plus the policy snapshot captured at acceptance."""

    call_id: str
    policy: dict[str, Any]


class ShardedQueue:
    """Shard by stable call hash so one call is always routed consistently."""

    def __init__(self, shard_count: int, capacity: int) -> None:
        """Create a fixed set of bounded FIFO shards."""
        self.queues = [asyncio.Queue[WorkItem](maxsize=capacity) for _ in range(shard_count)]

    def shard_for(self, call_id: str) -> int:
        """Return stable shard index independent of Python hash randomization."""
        digest = hashlib.sha256(call_id.encode("utf-8")).digest()
        return int.from_bytes(digest[:8], "big") % len(self.queues)

    async def put(self, item: WorkItem) -> None:
        """Enqueue without blocking; raise typed backpressure on saturation."""
        queue = self.queues[self.shard_for(item.call_id)]
        try:
            queue.put_nowait(item)
        except asyncio.QueueFull as exc:
            raise QueueFullError("processing queue is full; retry after backoff") from exc

    async def get(self, shard: int) -> WorkItem:
        """Wait for the next item in one shard."""
        return await self.queues[shard].get()

    def task_done(self, shard: int) -> None:
        """Mark one shard item as completed."""
        self.queues[shard].task_done()

    async def join(self) -> None:
        """Wait until all current shard queues are drained."""
        await asyncio.gather(*(queue.join() for queue in self.queues))

    def depth(self) -> int:
        """Return total enqueued work across all shards."""
        return sum(queue.qsize() for queue in self.queues)
