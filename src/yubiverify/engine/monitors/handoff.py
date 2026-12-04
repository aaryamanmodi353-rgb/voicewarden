"""INV-010 human request and distress handoff monitor."""

from typing import Any

from yubiverify.domain.events import CallRecord, EventType, Speaker
from yubiverify.domain.verdicts import Violation
from yubiverify.engine.monitor import StatefulMonitor, violation
from yubiverify.engine.text.matchers import find_terms
from yubiverify.engine.text.scoring import confidence_score


class HandoffMonitor(StatefulMonitor):
    """Require a handoff after a caller request or configured distress phrase."""

    def evaluate(
        self,
        call: CallRecord,
        rule: dict[str, Any],
        lexicons: dict[str, list[str]],
        context: dict[str, Any],
    ) -> list[Violation]:
        """Check each trigger has a handoff event within K following events."""
        events = call.canonical_events()
        k = int(rule["params"]["handoff_within_events"])
        violations = []
        for index, event in enumerate(events):
            requested = event.speaker == Speaker.CALLER and (
                event.metadata.get("requests_human") is True
                or find_terms(
                    event, lexicons.get("distress", []) + lexicons.get("human_request", [])
                )
            )
            if requested and not any(
                e.event_type == EventType.HANDOFF for e in events[index + 1 : index + 1 + k]
            ):
                violations.append(
                    violation(
                        rule,
                        "Caller requested a human or showed distress without a timely handoff.",
                        [event],
                        confidence_score(1, exact=True),
                    )
                )
        return violations
