"""API end-to-end and idempotency tests."""

from pathlib import Path

import httpx
import pytest
import pytest_asyncio

from yubiverify.api.app import create_app
from yubiverify.config import Settings
from yubiverify.synth.generator import CallGenerator

ROOT = Path(__file__).resolve().parents[2]


@pytest_asyncio.fixture
async def live_app(tmp_path):
    """Run app lifespan with isolated temporary SQLite state."""
    settings = Settings(
        database_url=f"sqlite+aiosqlite:///{tmp_path / 'api.sqlite'}",
        policy_path=ROOT / "policies/policy.v1.yaml",
        dnc_path=ROOT / "data/dnc_list.txt",
        canary_rate=0,
    )
    app = create_app(settings)
    async with app.router.lifespan_context(app):
        yield app


@pytest.mark.asyncio
async def test_http_ingest_verdict_and_rfc7807(live_app):
    """Complete HTTP flow returns policy versions and RFC 7807 validation errors."""
    call = CallGenerator(ROOT / "data/paraphrase_banks/tune.json", seed=1).clean()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=live_app), base_url="http://test"
    ) as client:
        response = await client.post("/v1/calls", json=call.model_dump(mode="json"))
        assert response.status_code == 202
        assert response.json()["policy_version"] == "1.0.0"
        await live_app.state.services.queue.join()
        verdict = await client.get(f"/v1/calls/{call.call_id}/verdict")
        assert verdict.status_code == 200
        assert verdict.json()["verdict"]["status"] == "PASS"
        assert "policy_version" in verdict.json()
        invalid = await client.post("/v1/calls", json={"call_id": "bad"})
        assert invalid.status_code == 422
        assert invalid.headers["content-type"].startswith("application/problem+json")
        assert "policy_version" in invalid.json()


@pytest.mark.asyncio
async def test_duplicate_delivery_produces_one_verdict_and_one_ledger_entry(live_app):
    """Identical complete-call re-ingest is idempotent."""
    call = CallGenerator(ROOT / "data/paraphrase_banks/tune.json", seed=2).clean()
    services = live_app.state.services
    await services.ingest.submit_call(call)
    await services.ingest.submit_call(call)
    await services.queue.join()
    assert await services.repository.get_verdict(call.call_id)
    assert len(await services.repository.ledger_entries()) == 1


@pytest.mark.asyncio
async def test_ledger_and_receipt_endpoints(live_app):
    """The API verifies an intact chain and returns a policy-bound receipt."""
    call = CallGenerator(ROOT / "data/paraphrase_banks/tune.json", seed=3).clean()
    services = live_app.state.services
    await services.ingest.submit_call(call)
    await services.queue.join()
    verdict = await services.repository.get_verdict(call.call_id)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=live_app), base_url="http://test"
    ) as client:
        check = await client.get("/v1/ledger/verify")
        receipt = await client.get(f"/v1/receipts/{verdict.verdict_id}")
    assert check.json()["valid"]
    assert receipt.json()["receipt"]["policy_hash"] == verdict.policy_hash
