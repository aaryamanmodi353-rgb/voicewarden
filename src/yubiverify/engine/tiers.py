"""Tiered policy evaluation with fail-closed uncertainty handling."""

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from yubiverify.domain.events import CallRecord
from yubiverify.domain.verdicts import Verdict, VerdictStatus
from yubiverify.engine.judge.base import Judge
from yubiverify.engine.judge.cache import JudgeCache
from yubiverify.engine.text.normalize import normalize_text
from yubiverify.policy.registry import evaluate_rules


class TieredEvaluator:
    """Run deterministic monitors, scoring, judge, and review routing."""

    def __init__(self, judge: Judge, cache: JudgeCache | None = None) -> None:
        """Initialize app-scoped evaluator dependencies."""
        self.judge = judge
        self.cache = cache or JudgeCache()

    async def evaluate(
        self,
        call: CallRecord,
        policy: dict[str, Any],
        lexicons: dict[str, list[str]],
        context: dict[str, Any] | None = None,
    ) -> Verdict:
        """Evaluate a complete call; failures always produce NEEDS_REVIEW."""
        started = datetime.now(UTC)
        violations, failures = evaluate_rules(call, policy, lexicons, context)
        if failures:
            status = VerdictStatus.NEEDS_REVIEW
        else:
            low = float(policy["tiers"]["uncertainty_low"])
            high = float(policy["tiers"]["uncertainty_high"])
            reviewed = []
            unresolved = False
            for item in violations:
                if low <= item.confidence <= high:
                    text = " ".join(span.excerpt for span in item.evidence)
                    key = self.cache.key(normalize_text(text), item.rule_id, policy["policy_hash"])
                    hit, answer = self.cache.get(key)
                    if not hit:
                        answer = await self.judge.confirm(item.rule_id, text, item.confidence)
                        self.cache.put(key, answer)
                    if answer is None:
                        unresolved = True
                    elif answer:
                        reviewed.append(item)
                else:
                    reviewed.append(item)
            violations = reviewed
            status = (
                VerdictStatus.NEEDS_REVIEW
                if unresolved
                else VerdictStatus.VIOLATION
                if violations
                else VerdictStatus.PASS
            )
        elapsed = (datetime.now(UTC) - started).total_seconds() * 1000
        return Verdict(
            verdict_id=str(uuid4()),
            call_id=call.call_id,
            status=status,
            violations=violations,
            policy_version=policy["version"],
            policy_hash=policy["policy_hash"],
            latency_ms=elapsed,
        )
