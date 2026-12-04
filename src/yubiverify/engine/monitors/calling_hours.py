"""INV-002 local calling-hours monitor."""

from datetime import time
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from yubiverify.domain.events import CallRecord
from yubiverify.domain.verdicts import Violation
from yubiverify.engine.monitor import StatefulMonitor, violation


class CallingHoursMonitor(StatefulMonitor):
    """Enforce the configured window in the callee's timezone."""

    def evaluate(
        self,
        call: CallRecord,
        rule: dict[str, Any],
        lexicons: dict[str, list[str]],
        context: dict[str, Any],
    ) -> list[Violation]:
        """Convert the call start instant to local time and check the rule window."""
        params = rule["params"]
        try:
            local = (
                call.started_at.astimezone(ZoneInfo(call.callee_timezone))
                .timetz()
                .replace(tzinfo=None)
            )
            start = time.fromisoformat(params["start_local"])
            end = time.fromisoformat(params["end_local"])
        except (ValueError, ZoneInfoNotFoundError, KeyError):
            return [
                violation(
                    rule, "Call timezone or configured calling window is invalid.", call.events
                )
            ]
        allowed = start <= local <= end if start <= end else (local >= start or local <= end)
        return (
            []
            if allowed
            else [
                violation(
                    rule,
                    "Call started outside the callee's allowed local calling window.",
                    call.events[:1],
                )
            ]
        )
