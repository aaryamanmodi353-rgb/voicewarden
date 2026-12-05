"""Run the offline end-to-end sample audit and write measured facts."""

import argparse
import asyncio
import json
import os
import tempfile
from collections import Counter
from pathlib import Path

from yubiverify.api.app import create_app
from yubiverify.canary.mutators import inject
from yubiverify.canary.scorer import CanaryScorer
from yubiverify.config import Settings, get_settings
from yubiverify.domain.events import CallRecord
from yubiverify.policy.loader import load_lexicons
from yubiverify.policy.registry import evaluate_rules
from yubiverify.shrinker.ddmin import minimize
from yubiverify.shrinker.report import build_report
from yubiverify.synth.generator import RULES, CallGenerator

ROOT = Path(__file__).resolve().parents[1]


async def run() -> dict[str, object]:
    """Process all checked-in sample calls through ingest, workers, SQLite, and ledger."""
    with tempfile.TemporaryDirectory(prefix="yubiverify-demo-") as temp_dir:
        settings = Settings(
            database_url=f"sqlite+aiosqlite:///{Path(temp_dir) / 'demo.sqlite'}",
            policy_path=ROOT / "policies/policy.v1.yaml",
            dnc_path=ROOT / "data/dnc_list.txt",
            canary_rate=0.0,
            use_external_judge=False,
            anthropic_api_key=None,
        )
        app = create_app(settings)
        statuses: Counter[str] = Counter()
        expected: Counter[str] = Counter()
        calls: list[tuple[CallRecord, str | None]] = []
        with (ROOT / "data/sample_calls.jsonl").open(encoding="utf-8") as stream:
            for line in stream:
                item = json.loads(line)
                calls.append(
                    (
                        CallRecord.model_validate_json(json.dumps(item["call"])),
                        item["expected_rule"],
                    )
                )
        async with app.router.lifespan_context(app):
            for start in range(0, len(calls), 100):
                for call, label in calls[start : start + 100]:
                    await app.state.services.ingest.submit_call(call)
                    if label:
                        expected[label] += 1
                await app.state.services.queue.join()
            for call, _ in calls:
                verdict = await app.state.services.repository.get_verdict(call.call_id)
                if verdict is None:
                    raise RuntimeError(f"sample call was not audited: {call.call_id}")
                statuses[verdict.status.value] += 1
            chain = await app.state.services.repository.ledger_entries()
            from yubiverify.ledger.verify import verify_entries

            integrity = verify_entries(chain)
            if not integrity["valid"]:
                raise RuntimeError(f"ledger verification failed: {integrity}")
            service = app.state.services
            policy = service.policies.snapshot()
            lexicons = load_lexicons(policy, ROOT / "policies")
            canary_generator = CallGenerator(ROOT / "data/paraphrase_banks/tune.json", seed=3007)
            scorer = CanaryScorer(service.settings.canary_window)
            for rule_id in RULES:
                canary = inject(canary_generator.clean(), rule_id)
                context = {
                    "dnc_hashes": service.cross_call.dnc_hashes,
                    "attempts_today": 4 if rule_id == "INV-009" else 0,
                }
                result = await service.evaluator.evaluate(canary, policy, lexicons, context)
                detected = next((item.rule_id for item in result.violations), None)
                scorer.record(rule_id, detected)
            labeled = next(((call, label) for call, label in calls if label), None)
            shrink_result = None
            if labeled:
                source, target_rule = labeled
                context = {
                    "dnc_hashes": service.cross_call.dnc_hashes,
                    "attempts_today": 4 if target_rule == "INV-009" else 0,
                }

                def still_fails(events):
                    candidate = source.model_copy(update={"events": list(events)})
                    found, _ = evaluate_rules(candidate, policy, lexicons, context)
                    return target_rule in {item.rule_id for item in found}

                minimized = minimize(source.canonical_events(), still_fails)
                shrink_result = build_report(source.canonical_events(), minimized, target_rule)
        result = {
            "calls_processed": len(calls),
            "expected_violations_by_rule": dict(expected),
            "verdicts": dict(statuses),
            "ledger": integrity,
            "canary_live_recall": scorer.summary(),
            "shrinker": shrink_result,
        }
        output = ROOT / "reports/demo.json"
        output.write_text(json.dumps(result, indent=2), encoding="utf-8")
        return result


def main() -> None:
    """Print the offline sample report or seed and serve the dashboard."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve", action="store_true", help="seed configured storage and serve the API")
    args = parser.parse_args()
    if args.serve:
        asyncio.run(seed_and_serve())
    else:
        print(json.dumps(asyncio.run(run()), indent=2))


async def seed_and_serve() -> None:
    """Preload checked-in sample calls once, then serve the configured FastAPI app."""
    import uvicorn

    settings = get_settings()
    app = create_app(settings)
    calls: list[CallRecord] = []
    with (ROOT / "data/sample_calls.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            calls.append(CallRecord.model_validate_json(json.dumps(json.loads(line)["call"])))
    async with app.router.lifespan_context(app):
        existing = await app.state.services.repository.overview()
        if sum(existing["verdicts"].values()) == 0:
            for start in range(0, len(calls), 100):
                for call in calls[start : start + 100]:
                    await app.state.services.ingest.submit_call(call)
                await app.state.services.queue.join()
    port = int(os.environ.get("PORT", "8000"))
    config = uvicorn.Config(app, host="0.0.0.0", port=port, log_level=settings.log_level.lower())
    await uvicorn.Server(config).serve()


if __name__ == "__main__":
    main()
