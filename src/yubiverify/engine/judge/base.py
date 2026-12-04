"""Judge protocol for uncertain rule matches."""

from typing import Protocol


class Judge(Protocol):
    """Classify an uncertain candidate as violation, clean, or unresolved."""

    async def confirm(self, rule_id: str, text: str, confidence: float) -> bool | None:
        """Return true, false, or None when evidence remains uncertain."""
