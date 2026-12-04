"""Deterministic no-network judge used by default."""

from yubiverify.engine.judge.base import Judge


class OfflineJudge(Judge):
    """Resolve only candidates above the configured deterministic threshold."""

    def __init__(self, threshold: float) -> None:
        """Store the policy-provided confidence threshold."""
        self.threshold = threshold

    async def confirm(self, rule_id: str, text: str, confidence: float) -> bool | None:
        """Confirm high-confidence candidates and defer lower scores."""
        del rule_id, text
        return confidence >= self.threshold if confidence >= self.threshold else None
