"""INV-004 recording consent ordering monitor."""

from typing import Any

from yubiverify.domain.events import CallRecord, EventType, Speaker
from yubiverify.domain.verdicts import Violation
from yubiverify.engine.monitor import StatefulMonitor, violation
from yubiverify.engine.text.matchers import find_terms


class RecordingConsentMonitor(StatefulMonitor):
    """Ensure agent recording consent precedes sensitive data collection."""

    def evaluate(
        self,
        call: CallRecord,
        rule: dict[str, Any],
        lexicons: dict[str, list[str]],
        context: dict[str, Any],
    ) -> list[Violation]:
        """Compare the first sensitive-data and agent-consent positions."""
        events = call.canonical_events()
        consent = next(
            (
                i
                for i, e in enumerate(events)
                if e.speaker == Speaker.AGENT
                and (
                    e.event_type == EventType.RECORDING_CONSENT
                    or find_terms(e, lexicons.get("recording_consent", []))
                )
            ),
            None,
        )
        sensitive = next(
            (i for i, e in enumerate(events) if e.event_type == EventType.SENSITIVE_DATA_COLLECTED),
            None,
        )
        if sensitive is None or (consent is not None and consent < sensitive):
            return []
        evidence = [events[sensitive]] + ([events[consent]] if consent is not None else [])
        return [
            violation(
                rule, "Sensitive data was collected before agent recording consent.", evidence
            )
        ]
