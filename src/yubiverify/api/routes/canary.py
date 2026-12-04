"""Canary quality status and synthetic canary execution."""

from typing import Any

from fastapi import APIRouter, Depends

from yubiverify.api.deps import policy_version, services
from yubiverify.canary.drift import drift_alerts
from yubiverify.canary.scorer import CanaryScorer
from yubiverify.synth.generator import RULES, CallGenerator

router = APIRouter(prefix="/v1/canary", tags=["canary"])


@router.get("/status")
async def canary_status(
    svc: Any = Depends(services), version: str = Depends(policy_version)
) -> dict[str, Any]:
    """Return recent recall and Wilson confidence interval per rule."""
    scorer = CanaryScorer(svc.settings.canary_window)
    for item in await svc.repository.canary_results(svc.settings.canary_window):
        scorer.record(item["expected_rule"], item["detected_rule"])
    summary = scorer.summary()
    return {
        "rules": summary,
        "drift_alerts": drift_alerts(summary, svc.settings.canary_slo),
        "policy_version": version,
    }


@router.post("/run")
async def run_canaries(
    svc: Any = Depends(services), version: str = Depends(policy_version)
) -> dict[str, Any]:
    """Run one synthetic injected call for each configured invariant."""
    generator = CallGenerator(svc.tune_bank, seed=svc.canary_seed)
    policy = svc.policies.snapshot()
    from yubiverify.policy.loader import load_lexicons

    lexicons = load_lexicons(policy, svc.policy_dir)
    rows = []
    for rule_id in RULES:
        call = generator.violating(rule_id)
        context = {
            "dnc_hashes": svc.cross_call.dnc_hashes,
            "attempts_today": 4 if rule_id == "INV-009" else 0,
        }
        verdict = await svc.evaluator.evaluate(call, policy, lexicons, context)
        detected = next((item.rule_id for item in verdict.violations), None)
        await svc.repository.record_canary(rule_id, detected, detected == rule_id)
        svc.canary_scorer.record(rule_id, detected)
        rows.append(
            {"expected_rule": rule_id, "detected_rule": detected, "passed": detected == rule_id}
        )
    await svc.metrics.increment("canaries_run", len(rows))
    return {"results": rows, "policy_version": version}
