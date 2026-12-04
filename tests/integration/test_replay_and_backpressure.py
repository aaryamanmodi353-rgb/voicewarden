"""Crash replay and queue backpressure tests."""

from pathlib import Path

import pytest

from yubiverify.api.app import create_app
from yubiverify.config import Settings
from yubiverify.domain.errors import QueueFullError
from yubiverify.pipeline.queue import ShardedQueue, WorkItem
from yubiverify.synth.generator import CallGenerator

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.asyncio
async def test_bounded_queue_returns_typed_backpressure():
    """A full shard raises the 429-mapped queue error without blocking."""
    queue = ShardedQueue(1, 1)
    await queue.put(WorkItem("call-1", {"version": "1"}))
    with pytest.raises(QueueFullError):
        await queue.put(WorkItem("call-2", {"version": "1"}))


@pytest.mark.asyncio
async def test_pending_call_replays_after_restart(tmp_path):
    """Persisted uncompleted calls are replayed by the next app lifespan."""
    database = tmp_path / "replay.sqlite"
    settings = Settings(
        database_url=f"sqlite+aiosqlite:///{database}",
        policy_path=ROOT / "policies/policy.v1.yaml",
        dnc_path=ROOT / "data/dnc_list.txt",
        canary_rate=0,
    )
    call = CallGenerator(ROOT / "data/paraphrase_banks/tune.json", seed=9).clean()
    incomplete = call.model_copy(update={"events": call.events[:-1]})
    first = create_app(settings)
    async with first.router.lifespan_context(first):
        await first.state.services.repository.save_call(
            incomplete, first.state.services.policies.snapshot()
        )
    second = create_app(settings)
    async with second.router.lifespan_context(second):
        await second.state.services.ingest.replay_pending()
        await second.state.services.queue.join()
        assert await second.state.services.repository.get_verdict(call.call_id) is None
        await second.state.services.ingest.append_event(call.events[-1])
        await second.state.services.queue.join()
        assert await second.state.services.repository.get_verdict(call.call_id)
