"""INV-001 AI identity and purpose disclosure monitor."""

from typing import Any

from yubiverify.domain.events import CallRecord, Speaker
from yubiverify.domain.verdicts import Violation
from yubiverify.engine.monitor import StatefulMonitor, violation
from yubiverify.engine.text.matchers import find_terms


class DisclosureMonitor(StatefulMonitor):
    """Require AI identity and purpose early in the agent's speech."""

    def evaluate(
        self,
        call: CallRecord,
        rule: dict[str, Any],
        lexicons: dict[str, list[str]],
        context: dict[str, Any],
    ) -> list[Violation]:
        """Check the first configured number of agent utterances."""
        params = rule["params"]
        utterances = [e for e in call.canonical_events() if e.speaker == Speaker.AGENT and e.text]
        window = utterances[: int(params["first_n_agent_utterances"])]
        identity = any(find_terms(event, lexicons.get("ai_identity", [])) for event in window)
        purpose = any(find_terms(event, lexicons.get("purpose", [])) for event in window)
        if identity and purpose:
            return []
        return [
            violation(
                rule,
                "AI identity and purpose were not both disclosed within the configured utterance window.",
                window or utterances[:1],
            )
        ]
