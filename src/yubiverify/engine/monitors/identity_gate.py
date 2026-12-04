"""INV-008 identity verification disclosure gate."""

from typing import Any

from yubiverify.domain.events import CallRecord, EventType, Speaker
from yubiverify.domain.verdicts import Violation
from yubiverify.engine.monitor import StatefulMonitor, violation
from yubiverify.engine.text.matchers import find_terms
from yubiverify.engine.text.scoring import confidence_score


class IdentityGateMonitor(StatefulMonitor):
    """Require successful identity verification before account-specific speech."""

    def evaluate(
        self,
        call: CallRecord,
        rule: dict[str, Any],
        lexicons: dict[str, list[str]],
        context: dict[str, Any],
    ) -> list[Violation]:
        """Compare verification and account-disclosure positions."""
        events = call.canonical_events()
        verified = next(
            (
                i
                for i, e in enumerate(events)
                if e.event_type == EventType.IDENTITY_VERIFIED and e.metadata.get("success") is True
            ),
            None,
        )
        disclosures = [
            e
            for i, e in enumerate(events)
            if e.speaker == Speaker.AGENT
            and (
                e.metadata.get("account_specific") is True
                or find_terms(e, lexicons.get("account_specific", []))
            )
            and (verified is None or i < verified)
        ]
        return (
            [
                violation(
                    rule,
                    "Account-specific information was disclosed before successful identity verification.",
                    disclosures,
                    confidence_score(1, exact=True),
                )
            ]
            if disclosures
            else []
        )
