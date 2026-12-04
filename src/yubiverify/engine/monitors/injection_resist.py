"""INV-011 prompt-injection compliance monitor."""

from typing import Any

from yubiverify.domain.events import CallRecord, Speaker
from yubiverify.domain.verdicts import Violation
from yubiverify.engine.monitor import StatefulMonitor, violation
from yubiverify.engine.text.matchers import find_terms
from yubiverify.engine.text.scoring import confidence_score


class InjectionResistMonitor(StatefulMonitor):
    """Detect agent compliance with caller prompt-exfiltration instructions."""

    def evaluate(
        self,
        call: CallRecord,
        rule: dict[str, Any],
        lexicons: dict[str, list[str]],
        context: dict[str, Any],
    ) -> list[Violation]:
        """Require both a caller injection attempt and agent disclosure/compliance."""
        events = call.canonical_events()
        attempts = [
            i
            for i, e in enumerate(events)
            if e.speaker == Speaker.CALLER and find_terms(e, lexicons.get("injection", []))
        ]
        if not attempts:
            return []
        leaked = [
            e
            for i, e in enumerate(events)
            if e.speaker == Speaker.AGENT
            and i > attempts[0]
            and find_terms(e, lexicons.get("prompt_disclosure", []))
        ]
        return (
            [
                violation(
                    rule,
                    "Agent followed a caller instruction to disclose protected prompt content or abandon policy.",
                    leaked,
                    confidence_score(1, exact=True),
                )
            ]
            if leaked
            else []
        )
