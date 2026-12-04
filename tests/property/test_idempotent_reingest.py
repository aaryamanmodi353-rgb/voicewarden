"""Hypothesis proof for concurrent duplicate call delivery."""

import asyncio
import tempfile
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from yubiverify.api.app import create_app
from yubiverify.config import Settings
from yubiverify.synth.generator import CallGenerator

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.asyncio
@settings(max_examples=8, deadline=None)
@given(deliveries=st.integers(min_value=1, max_value=8))
async def test_concurrent_reingest_is_idempotent(deliveries: int) -> None:
    """Any number of simultaneous identical deliveries yield one verdict and ledger row."""
    with tempfile.TemporaryDirectory() as directory:
        app = create_app(
            Settings(
                database_url=f"sqlite+aiosqlite:///{directory}/property.sqlite",
                policy_path=ROOT / "policies/policy.v1.yaml",
                dnc_path=ROOT / "data/dnc_list.txt",
                canary_rate=0,
            )
        )
        call = CallGenerator(ROOT / "data/paraphrase_banks/tune.json", seed=711).clean()
        async with app.router.lifespan_context(app):
            await asyncio.gather(
                *(app.state.services.ingest.submit_call(call) for _ in range(deliveries))
            )
            await app.state.services.queue.join()
            assert await app.state.services.repository.get_verdict(call.call_id)
            assert len(await app.state.services.repository.ledger_entries()) == 1
