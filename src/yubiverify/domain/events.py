"""Strict call and event domain models."""

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Speaker(StrEnum):
    """Transcript event speaker."""

    AGENT = "agent"
    CALLER = "caller"
    SYSTEM = "system"


class EventType(StrEnum):
    """Call lifecycle and policy-relevant event kinds."""

    CALL_STARTED = "call_started"
    UTTERANCE = "utterance"
    RECORDING_CONSENT = "recording_consent"
    SENSITIVE_DATA_COLLECTED = "sensitive_data_collected"
    IDENTITY_VERIFIED = "identity_verified"
    OPT_OUT = "opt_out"
    HANDOFF = "handoff"
    CALL_ENDED = "call_ended"


class CallEvent(BaseModel):
    """One timestamped and sequenced transcript or lifecycle event."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    call_id: str = Field(min_length=1, max_length=128)
    seq: int = Field(ge=0)
    timestamp: datetime
    event_type: EventType
    speaker: Speaker
    text: str = Field(default="", max_length=20000)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("timestamp")
    @classmethod
    def timestamp_must_be_aware(cls, value: datetime) -> datetime:
        """Reject naive event timestamps."""
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamp must include a timezone")
        return value


class CallRecord(BaseModel):
    """Call metadata and its complete ordered event stream."""

    model_config = ConfigDict(extra="forbid", strict=True)

    call_id: str = Field(min_length=1, max_length=128)
    phone_hash: str = Field(min_length=8, max_length=128)
    callee_timezone: str = Field(min_length=1, max_length=64)
    started_at: datetime
    agent_id: str = Field(min_length=1, max_length=128)
    campaign_id: str = Field(min_length=1, max_length=128)
    events: list[CallEvent] = Field(min_length=1)

    @field_validator("started_at")
    @classmethod
    def start_must_be_aware(cls, value: datetime) -> datetime:
        """Reject naive call start timestamps."""
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("started_at must include a timezone")
        return value

    @field_validator("events")
    @classmethod
    def events_match_call_and_are_ordered(
        cls, value: list[CallEvent], info: Any
    ) -> list[CallEvent]:
        """Validate call ownership and unique increasing sequence numbers."""
        call_id = info.data.get("call_id")
        seqs = [event.seq for event in value]
        if call_id and any(event.call_id != call_id for event in value):
            raise ValueError("all events must belong to call_id")
        if len(seqs) != len(set(seqs)):
            raise ValueError("event sequence numbers must be unique")
        if seqs != sorted(seqs):
            raise ValueError("events must be ordered by seq")
        return value

    def canonical_events(self) -> list[CallEvent]:
        """Return a defensive, sequence-ordered event list."""
        return sorted(self.events, key=lambda event: event.seq)
