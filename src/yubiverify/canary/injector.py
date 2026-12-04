"""Rate-limited synthetic canary metadata isolation."""

import hashlib
import hmac
import secrets
from dataclasses import dataclass

from yubiverify.canary.mutators import inject
from yubiverify.domain.events import CallRecord


@dataclass(frozen=True)
class CanaryCase:
    """Detector-visible event copy plus scorer-only expected rule and marker."""

    call: CallRecord
    expected_rule: str
    marker: str


class CanaryInjector:
    """Create isolated synthetic canaries without exposing labels to monitors."""

    def __init__(self, rate: float = 0.01, secret: bytes | None = None) -> None:
        """Set configured sample rate and a private HMAC key."""
        self.rate = rate
        self._secret = secret or secrets.token_bytes(32)

    def create(self, clean: CallRecord, rule_id: str, sample: float = 0.0) -> CanaryCase | None:
        """Mutate a clean synthetic copy only when it falls in the configured rate."""
        if sample >= self.rate:
            return None
        token = f"{clean.call_id}:{rule_id}".encode()
        marker = hmac.new(self._secret, token, hashlib.sha256).hexdigest()
        return CanaryCase(call=inject(clean, rule_id), expected_rule=rule_id, marker=marker)
