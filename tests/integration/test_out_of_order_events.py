"""Out-of-order streaming events are assembled in sequence order."""

from pathlib import Path

import pytest

from yubiverify.api.app import create_app
from yubiverify.config import Settings
from yubiverify.synth.generator import CallGenerator

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.asyncio
async def test_events_within_reorder_window_are_evaluated_in_sequence(tmp_path):
    """A bounded out-of-order arrival is sorted before terminal evaluation."""
    app = create_app(
        Settings(
            database_url=f"sqlite+aiosqlite:///{tmp_path / 'ordered.sqlite'}",
            policy_path=ROOT / "policies/policy.v1.yaml",
            dnc_path=ROOT / "data/dnc_list.txt",
            canary_rate=0,
        )
    )
    call = CallGenerator(ROOT / "data/paraphrase_banks/tune.json", seed=812).clean()
    async with app.router.lifespan_context(app):
        await app.state.services.ingest.submit_call(
            call.model_copy(update={"events": call.events[:2]})
        )
        for event in (call.events[4], call.events[3], call.events[2], call.events[5]):
            await app.state.services.ingest.append_event(event)
        await app.state.services.queue.join()
        loaded = await app.state.services.repository.load_call(call.call_id)
        assert [event.seq for event in loaded.canonical_events()] == list(range(6))
        assert await app.state.services.repository.get_verdict(call.call_id)
