"""Concurrent duplicate submission proof."""

import asyncio
from pathlib import Path

import pytest

from yubiverify.api.app import create_app
from yubiverify.config import Settings
from yubiverify.synth.generator import CallGenerator

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.asyncio
async def test_fifty_concurrent_submitters_create_one_verdict(tmp_path):
    """Fifty concurrent re-deliveries result in one canonical verdict and chain entry."""
    app = create_app(
        Settings(
            database_url=f"sqlite+aiosqlite:///{tmp_path / 'parallel.sqlite'}",
            policy_path=ROOT / "policies/policy.v1.yaml",
            dnc_path=ROOT / "data/dnc_list.txt",
            canary_rate=0,
        )
    )
    call = CallGenerator(ROOT / "data/paraphrase_banks/tune.json", seed=50).clean()
    async with app.router.lifespan_context(app):
        await asyncio.gather(*(app.state.services.ingest.submit_call(call) for _ in range(50)))
        await app.state.services.queue.join()
        assert await app.state.services.repository.get_verdict(call.call_id)
        assert len(await app.state.services.repository.ledger_entries()) == 1
