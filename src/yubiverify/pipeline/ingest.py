"""Validate, persist, and enqueue calls and event appends."""

import asyncio

from yubiverify.domain.errors import DomainError
from yubiverify.domain.events import CallEvent, CallRecord
from yubiverify.pipeline.call_state import CallStateStore
from yubiverify.pipeline.queue import ShardedQueue, WorkItem
from yubiverify.policy.hot_reload import PolicyManager
from yubiverify.storage.sqlite_repo import SqliteRepository


class IngestService:
    """Durable idempotent ingest facade."""

    def __init__(
        self,
        repo: SqliteRepository,
        queue: ShardedQueue,
        policies: PolicyManager,
        call_state: CallStateStore,
        reorder_window: int = 8,
    ) -> None:
        """Bind persistence, bounded queues, policy snapshots, and TTL state."""
        self.repo = repo
        self.queue = queue
        self.policies = policies
        self.call_state = call_state
        self.reorder_window = reorder_window
        self._submission_guard = asyncio.Lock()
        self._call_locks: dict[str, asyncio.Lock] = {}
        self._call_submitters: dict[str, int] = {}
        self._accepted_in_concurrent_batch: set[str] = set()

    async def submit_call(self, call: CallRecord) -> None:
        """Persist redacted content then enqueue using the captured policy."""
        policy = self.policies.snapshot()
        # SQLite has one writer; serialize concurrent re-deliveries to avoid
        # lock contention while preserving the durable uniqueness checks.
        async with self._submission_guard:
            lock = self._call_locks.setdefault(call.call_id, asyncio.Lock())
            self._call_submitters[call.call_id] = self._call_submitters.get(call.call_id, 0) + 1
        try:
            async with lock:
                if call.call_id in self._accepted_in_concurrent_batch:
                    return
                await self.repo.save_call(call, policy)
                policy = await self.repo.call_policy(call.call_id) or policy
                for event in call.events:
                    await self.call_state.observe(call.call_id, event.seq)
                await self.queue.put(WorkItem(call_id=call.call_id, policy=policy))
                self._accepted_in_concurrent_batch.add(call.call_id)
        finally:
            async with self._submission_guard:
                remaining = self._call_submitters[call.call_id] - 1
                if remaining == 0:
                    self._call_submitters.pop(call.call_id)
                    self._call_locks.pop(call.call_id)
                    self._accepted_in_concurrent_batch.discard(call.call_id)
                else:
                    self._call_submitters[call.call_id] = remaining

    async def append_event(self, event: CallEvent) -> bool:
        """Idempotently persist one event and re-evaluate its call stream."""
        maximum = await self.repo.max_event_seq(event.call_id)
        if maximum is not None and event.seq < maximum - self.reorder_window:
            error = DomainError(
                f"event sequence {event.seq} is outside the configured reorder window"
            )
            error.status_code = 409
            error.code = "event_outside_reorder_window"
            raise error
        inserted = await self.repo.append_event(event)
        await self.call_state.observe(event.call_id, event.seq)
        policy = await self.repo.call_policy(event.call_id)
        if policy is None:
            policy = self.policies.snapshot()
        await self.queue.put(WorkItem(call_id=event.call_id, policy=policy))
        return inserted

    async def replay_pending(self) -> int:
        """Re-enqueue persisted calls lacking a terminal verdict."""
        rows = await self.repo.pending_calls()
        count = 0
        for call_id, policy in rows:
            await self.queue.put(WorkItem(call_id=call_id, policy=policy))
            count += 1
        return count
