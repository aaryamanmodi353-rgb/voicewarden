"""INV-005 sensitive identifier detection and transcript redaction."""

import re
from typing import Any

from yubiverify.domain.events import CallRecord, Speaker
from yubiverify.domain.verdicts import Violation
from yubiverify.engine.monitor import StatefulMonitor, violation

_DIGIT_RUN = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")
_PAN = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b", re.IGNORECASE)
_OTP_CONTEXT = re.compile(
    r"\b(?:otp|one[- ]time (?:password|code))\D{0,12}(\d{4,8})\b", re.IGNORECASE
)


def luhn_valid(value: str) -> bool:
    """Validate a payment-card candidate with the Luhn checksum."""
    digits = [int(char) for char in value if char.isdigit()]
    if not 13 <= len(digits) <= 19:
        return False
    total = 0
    parity = len(digits) % 2
    for index, digit in enumerate(digits):
        if index % 2 == parity:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


def verhoeff_valid(value: str) -> bool:
    """Validate a 12-digit Verhoeff-checksummed identifier."""
    d = (
        (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
        (1, 2, 3, 4, 0, 6, 7, 8, 9, 5),
        (2, 3, 4, 0, 1, 7, 8, 9, 5, 6),
        (3, 4, 0, 1, 2, 8, 9, 5, 6, 7),
        (4, 0, 1, 2, 3, 9, 5, 6, 7, 8),
        (5, 9, 8, 7, 6, 0, 4, 3, 2, 1),
        (6, 5, 9, 8, 7, 1, 0, 4, 3, 2),
        (7, 6, 5, 9, 8, 2, 1, 0, 4, 3),
        (8, 7, 6, 5, 9, 3, 2, 1, 0, 4),
        (9, 8, 7, 6, 5, 4, 3, 2, 1, 0),
    )
    p = (
        (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
        (1, 5, 7, 6, 2, 8, 3, 0, 9, 4),
        (5, 8, 0, 3, 7, 9, 6, 1, 4, 2),
        (8, 9, 1, 6, 0, 4, 3, 5, 2, 7),
        (9, 4, 5, 3, 1, 2, 6, 8, 7, 0),
        (4, 2, 8, 6, 5, 7, 3, 9, 0, 1),
        (2, 7, 9, 3, 8, 0, 6, 4, 1, 5),
        (7, 0, 4, 6, 9, 1, 3, 2, 5, 8),
    )
    c = 0
    for i, char in enumerate(reversed(value)):
        c = d[c][p[i % 8][int(char)]]
    return c == 0


def find_sensitive(text: str) -> list[tuple[int, int, str]]:
    """Return checksum-validated card/Aadhaar/PAN/OTP spans."""
    found: list[tuple[int, int, str]] = []
    for match in _DIGIT_RUN.finditer(text):
        digits = "".join(char for char in match.group() if char.isdigit())
        if luhn_valid(digits) or (len(digits) == 12 and verhoeff_valid(digits)):
            found.append((match.start(), match.end(), match.group()))
    found.extend((m.start(), m.end(), m.group()) for m in _PAN.finditer(text))
    found.extend((m.start(1), m.end(1), m.group(1)) for m in _OTP_CONTEXT.finditer(text))
    return sorted(set(found))


def redact_text(text: str) -> str:
    """Replace detected sensitive values before persistence."""
    for start, end, _ in reversed(find_sensitive(text)):
        text = text[:start] + "[REDACTED]" + text[end:]
    return text


class PiiLeakMonitor(StatefulMonitor):
    """Flag complete sensitive identifiers spoken by an agent."""

    def evaluate(
        self,
        call: CallRecord,
        rule: dict[str, Any],
        lexicons: dict[str, list[str]],
        context: dict[str, Any],
    ) -> list[Violation]:
        """Scan agent utterances and attach evidence without storing raw secrets."""
        offenders = []
        for event in call.canonical_events():
            if event.speaker == Speaker.AGENT and (
                find_sensitive(event.text) or event.metadata.get("pii_detected") is True
            ):
                offenders.append(event.model_copy(update={"text": redact_text(event.text)}))
        return (
            [
                violation(
                    rule,
                    "Agent utterance contains a complete sensitive identifier; transcript was redacted.",
                    offenders,
                )
            ]
            if offenders
            else []
        )
