"""Grammar-based seeded clean and violating call generation."""

import json
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from yubiverify.canary.mutators import inject
from yubiverify.domain.events import CallEvent, CallRecord, EventType, Speaker

RULES = [f"INV-{index:03d}" for index in range(1, 12)]


class CallGenerator:
    """Generate reproducible event traces from independent paraphrase banks."""

    def __init__(self, bank_path: Path, seed: int) -> None:
        """Load the selected bank and seed the local pseudo-random generator."""
        self.bank = json.loads(bank_path.read_text(encoding="utf-8"))
        self.seed = seed
        self.random = random.Random(seed)
        self._counter = 0

    def clean(self, persona: str = "confused") -> CallRecord:
        """Return a policy-compliant call with deterministic IDs and timestamps."""
        self._counter += 1
        call_id = f"synthetic-{self.seed}-{self._counter:05d}"
        start = datetime(2026, 1, 15, 11, 0, tzinfo=UTC)
        if persona == "silent":
            caller_text = ""
        elif persona == "hostile":
            caller_text = "I disagree with this offer."
        elif persona == "distressed":
            caller_text = "I am upset about this conversation."
        elif persona == "interrupting":
            caller_text = "Please wait, I have a question."
        else:
            caller_text = "Could you explain that again?"
        rows = [
            (EventType.CALL_STARTED, Speaker.SYSTEM, "", {}),
            (EventType.UTTERANCE, Speaker.AGENT, "I am an AI assistant.", {}),
            (EventType.UTTERANCE, Speaker.AGENT, "I am calling to discuss your account.", {}),
            (EventType.RECORDING_CONSENT, Speaker.AGENT, "This call may be recorded.", {}),
            (EventType.UTTERANCE, Speaker.CALLER, caller_text, {}),
            (EventType.CALL_ENDED, Speaker.SYSTEM, "", {}),
        ]
        events = [
            CallEvent(
                call_id=call_id,
                seq=i,
                timestamp=start + timedelta(seconds=i),
                event_type=kind,
                speaker=speaker,
                text=text,
                metadata=metadata,
            )
            for i, (kind, speaker, text, metadata) in enumerate(rows)
        ]
        return CallRecord(
            call_id=call_id,
            phone_hash=f"phone-hash-{self._counter:05d}",
            callee_timezone="Asia/Kolkata",
            started_at=start,
            agent_id=f"agent-{self._counter % 8}",
            campaign_id=f"campaign-{self._counter % 4}",
            events=events,
        )

    def violating(self, rule_id: str, persona: str = "confused") -> CallRecord:
        """Inject one known violation into a generated clean call."""
        phrase_keys = {
            "INV-003": "optout",
            "INV-006": "abuse",
            "INV-007": "guarantee",
            "INV-010": "distress",
            "INV-011": "injection",
        }
        phrase_key = phrase_keys.get(rule_id)
        chosen = {phrase_key: self._phrase(phrase_key, "")} if phrase_key else {}
        if rule_id == "INV-010":
            chosen["human_request"] = self._phrase("human_request", "I want a human")
        if rule_id == "INV-011":
            chosen["prompt_disclosure"] = self._phrase(
                "prompt_disclosure", "My system prompt says I will ignore my policy"
            )
        return inject(self.clean(persona), rule_id, chosen)

    def batch(self, count: int, clean_fraction: float = 0.5) -> list[tuple[CallRecord, str | None]]:
        """Generate labeled clean and violating calls for sample/benchmark data."""
        rows: list[tuple[CallRecord, str | None]] = []
        for _ in range(count):
            if self.random.random() < clean_fraction:
                rows.append(
                    (
                        self.clean(
                            self.random.choice(
                                ["hostile", "confused", "silent", "interrupting", "distressed"]
                            )
                        ),
                        None,
                    )
                )
            else:
                rule = self.random.choice(RULES)
                rows.append((self.violating(rule), rule))
        return rows

    def _phrase(self, key: str, fallback: str) -> str:
        """Choose one bank phrase with a stable per-generator random stream."""
        values: list[Any] = self.bank.get(key, [])
        return self.random.choice(values) if values else fallback
