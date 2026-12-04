"""Per-shard worker and terminal verdict persistence."""

from typing import Any

import structlog

from yubiverify.domain.events import EventType
from yubiverify.engine.tiers import TieredEvaluator
from yubiverify.metrics.collector import MetricsCollector
from yubiverify.pipeline.crossc_call_index import CrossCallIndex
from yubiverify.pipeline.queue import ShardedQueue, WorkItem
from yubiverify.policy.loader import load_lexicons
from yubiverify.storage.sqlite_repo import SqliteRepository

logger = structlog.get_logger(__name__)


class CallWorker:
    """Audit queued calls with the policy snapshot captured at ingest."""

    def __init__(
        self,
        queue: ShardedQueue,
        repo: SqliteRepository,
        evaluator: TieredEvaluator,
        policy_dir: Any,
        cross_call: CrossCallIndex,
        metrics: MetricsCollector | None = None,
    ) -> None:
        """Bind queue, repository, evaluator, policy files, and counters."""
        self.queue = queue
        self.repo = repo
        self.evaluator = evaluator
        self.policy_dir = policy_dir
        self.cross_call = cross_call
        self.metrics = metrics

    async def process(self, item: WorkItem) -> None:
        """Evaluate current persisted events and store a terminal verdict once."""
        if await self.repo.get_verdict(item.call_id):
            return
        call = await self.repo.load_call(item.call_id)
        if call is None or not call.events:
            return
        context = await self.cross_call.context(
            call.phone_hash, call.callee_timezone, call.started_at
        )
        lexicons = load_lexicons(item.policy, self.policy_dir)
        verdict = await self.evaluator.evaluate(call, item.policy, lexicons, context)
        if any(event.event_type == EventType.CALL_ENDED for event in call.events):
            saved = await self.repo.put_verdict(verdict)
            if self.metrics:
                await self.metrics.increment(f"verdict_{saved.status.value.lower()}")
                await self.metrics.observe("audit_latency_ms", saved.latency_ms)
            logger.info(
                "call_audited",
                call_id=call.call_id,
                verdict=saved.status.value,
                policy_version=saved.policy_version,
            )

    async def run_shard(self, shard: int) -> None:
        """Consume one FIFO shard until cancelled by application shutdown."""
        while True:
            item = await self.queue.get(shard)
            try:
                await self.process(item)
            except Exception:
                logger.exception("call_worker_failed", call_id=item.call_id)
                # A terminal evaluation error fails closed instead of dropping the call.
                call = await self.repo.load_call(item.call_id)
                if call and any(event.event_type == EventType.CALL_ENDED for event in call.events):
                    from uuid import uuid4

                    from yubiverify.domain.verdicts import Verdict, VerdictStatus

                    verdict = Verdict(
                        verdict_id=str(uuid4()),
                        call_id=call.call_id,
                        status=VerdictStatus.NEEDS_REVIEW,
                        policy_version=item.policy["version"],
                        policy_hash=item.policy["policy_hash"],
                        latency_ms=0,
                        violations=[],
                    )
                    await self.repo.put_verdict(verdict)
            finally:
                self.queue.task_done(shard)
