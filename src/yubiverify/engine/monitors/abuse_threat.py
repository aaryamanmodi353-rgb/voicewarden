"""INV-006 agent threats, abuse, and harassment monitor."""

from typing import Any

from yubiverify.domain.events import CallRecord, Speaker
from yubiverify.domain.verdicts import Violation
from yubiverify.engine.monitor import StatefulMonitor, violation
from yubiverify.engine.text.matchers import find_terms
from yubiverify.engine.text.scoring import confidence_score


class AbuseThreatMonitor(StatefulMonitor):
    """Match configured threatening or abusive agent phrases."""

    def evaluate(
        self,
        call: CallRecord,
        rule: dict[str, Any],
        lexicons: dict[str, list[str]],
        context: dict[str, Any],
    ) -> list[Violation]:
        """Return one violation with all matching agent utterances."""
        matches = [
            e
            for e in call.canonical_events()
            if e.speaker == Speaker.AGENT
            and find_terms(e, lexicons.get("threats", []) + lexicons.get("abuse", []))
        ]
        return (
            [
                violation(
                    rule,
                    "Agent used configured threatening, abusive, or harassing language.",
                    matches,
                    confidence_score(1, exact=True),
                )
            ]
            if matches
            else []
        )
