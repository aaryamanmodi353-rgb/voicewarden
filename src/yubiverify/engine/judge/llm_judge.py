"""Budget-capped optional Anthropic judge; never used by offline demo."""

import httpx

from yubiverify.engine.judge.base import Judge


class AnthropicJudge(Judge):
    """Call the Anthropic Messages API only when explicitly configured."""

    def __init__(self, api_key: str, model: str, timeout_seconds: float, budget: int) -> None:
        """Set credentials and request budget for this app-scoped judge."""
        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.remaining = budget

    async def confirm(self, rule_id: str, text: str, confidence: float) -> bool | None:
        """Request a constrained binary classification; fail closed on errors."""
        if self.remaining <= 0:
            return None
        self.remaining -= 1
        prompt = f"Rule {rule_id}. Candidate confidence {confidence:.3f}. Does this text violate the rule? Answer only YES or NO.\n{text[:4000]}"
        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": self.api_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json={
                        "model": self.model,
                        "max_tokens": 8,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                )
                response.raise_for_status()
                answer = response.json()["content"][0]["text"].strip().upper()
                return True if answer == "YES" else False if answer == "NO" else None
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError):
            return None
