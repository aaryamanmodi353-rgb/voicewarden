"""Evidence-preserving phrase matching with local negation handling."""

import re
from datetime import UTC, datetime

from yubiverify.domain.events import CallEvent, EventType, Speaker
from yubiverify.domain.verdicts import EvidenceSpan
from yubiverify.engine.text.normalize import normalize_text

_NEGATIONS = ("not", "never", "won't", "will not", "don't", "do not", "cannot", "can't")


def find_terms(
    event: CallEvent, terms: list[str], negation_aware: bool = True
) -> list[EvidenceSpan]:
    """Find configured phrases in an event and return transcript evidence offsets."""
    source = normalize_text(event.text)
    matches: list[EvidenceSpan] = []
    for term in terms:
        normalized = normalize_text(term)
        if not normalized:
            continue
        for match in re.finditer(r"(?<!\w)" + re.escape(normalized) + r"(?!\w)", source):
            prefix = source[max(0, match.start() - 36) : match.start()]
            if negation_aware and any(
                re.search(r"\b" + re.escape(token) + r"\b[^.!?]{0,24}$", prefix)
                for token in _NEGATIONS
            ):
                continue
            # Normalization can change offsets; store the full original event as auditable evidence.
            matches.append(
                EvidenceSpan(seq=event.seq, start=0, end=len(event.text), excerpt=event.text[:500])
            )
            break
    return matches


def any_term(text: str, terms: list[str], negation_aware: bool = True) -> bool:
    """Return whether a phrase list has a non-negated match in text."""
    event = CallEvent(
        call_id="matcher",
        seq=0,
        timestamp=datetime(2026, 1, 1, tzinfo=UTC),
        event_type=EventType.UTTERANCE,
        speaker=Speaker.AGENT,
        text=text,
    )
    return bool(find_terms(event, terms, negation_aware))
