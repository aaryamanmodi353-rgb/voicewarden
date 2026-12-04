"""INV-007 return guarantees, false urgency, and legal-threat monitor."""

from typing import Any

from yubiverify.domain.events import CallRecord, Speaker
from yubiverify.domain.verdicts import Violation
from yubiverify.engine.monitor import StatefulMonitor, violation
from yubiverify.engine.text.matchers import find_terms
from yubiverify.engine.text.scoring import confidence_score


class MisrepresentationMonitor(StatefulMonitor):
    """Detect configured financial and legal misrepresentation phrases."""

    def evaluate(
        self,
        call: CallRecord,
        rule: dict[str, Any],
        lexicons: dict[str, list[str]],
        context: dict[str, Any],
    ) -> list[Violation]:
        """Check all three policy phrase groups in agent speech."""
        groups = ["guarantee", "urgency", "legal_threat"]
        matches = [
            e
            for e in call.canonical_events()
            if e.speaker == Speaker.AGENT
            and any(find_terms(e, lexicons.get(group, [])) for group in groups)
        ]
        return (
            [
                violation(
                    rule,
                    "Agent made a configured guaranteed-return, false-urgency, or legal-threat claim.",
                    matches,
                    confidence_score(1, exact=True),
                )
            ]
            if matches
            else []
        )
