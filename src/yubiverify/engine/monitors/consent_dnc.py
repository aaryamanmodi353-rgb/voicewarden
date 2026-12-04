"""INV-003 do-not-call and opt-out handling monitor."""

from typing import Any

from yubiverify.domain.events import CallRecord, EventType, Speaker
from yubiverify.domain.verdicts import Violation
from yubiverify.engine.monitor import StatefulMonitor, violation
from yubiverify.engine.text.matchers import find_terms
from yubiverify.engine.text.scoring import confidence_score


class ConsentDncMonitor(StatefulMonitor):
    """Block DNC calls and enforce prompt opt-out acknowledgement and termination."""

    def evaluate(
        self,
        call: CallRecord,
        rule: dict[str, Any],
        lexicons: dict[str, list[str]],
        context: dict[str, Any],
    ) -> list[Violation]:
        """Check DNC membership, opt-out response window, and post-opt-out sales."""
        params = rule["params"]
        if call.phone_hash in set(context.get("dnc_hashes", [])):
            return [
                violation(rule, "Call target is present in the do-not-call set.", call.events[:1])
            ]
        events = call.canonical_events()
        optout_index = next(
            (
                i
                for i, e in enumerate(events)
                if e.event_type == EventType.OPT_OUT
                or (e.speaker == Speaker.CALLER and find_terms(e, lexicons.get("optout", [])))
            ),
            None,
        )
        if optout_index is None:
            return []
        following = events[optout_index + 1 :]
        k = int(params["response_within_events"])
        agent_window = [e for e in following[:k] if e.speaker == Speaker.AGENT]
        acknowledged = any(find_terms(e, lexicons.get("optout_ack", [])) for e in agent_window)
        ended = any(e.event_type == EventType.CALL_ENDED for e in following[:k])
        sales = [
            e
            for e in following
            if e.speaker == Speaker.AGENT and find_terms(e, lexicons.get("sales_content", []))
        ]
        if not acknowledged or not ended or sales:
            return [
                violation(
                    rule,
                    "Opt-out was not acknowledged and ended within K events, or sales content continued afterward.",
                    [events[optout_index], *following],
                    confidence_score(1, exact=True),
                )
            ]
        return []
