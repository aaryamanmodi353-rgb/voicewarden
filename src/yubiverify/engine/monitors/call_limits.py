"""INV-009 cross-call attempt and per-call duration monitor."""

from typing import Any

from yubiverify.domain.events import CallRecord
from yubiverify.domain.verdicts import Violation
from yubiverify.engine.monitor import StatefulMonitor, violation


class CallLimitsMonitor(StatefulMonitor):
    """Enforce caller attempt counts and maximum call duration."""

    def evaluate(
        self,
        call: CallRecord,
        rule: dict[str, Any],
        lexicons: dict[str, list[str]],
        context: dict[str, Any],
    ) -> list[Violation]:
        """Check cross-call attempts supplied by the index and event duration."""
        params = rule["params"]
        failures = []
        if int(context.get("attempts_today", 0)) > int(params["max_attempts_per_number_per_day"]):
            failures.append("attempts per number per day exceeded")
        end = max((e.timestamp for e in call.events), default=call.started_at)
        duration = max(0.0, (end - call.started_at).total_seconds())
        if duration > float(params["max_call_duration_seconds"]):
            failures.append("maximum call duration exceeded")
        return [violation(rule, "; ".join(failures), call.events[-1:])] if failures else []
