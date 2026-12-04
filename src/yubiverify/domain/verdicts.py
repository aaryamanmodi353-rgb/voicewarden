"""Structured verdict and evidence models."""

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class VerdictStatus(StrEnum):
    """Terminal audit outcome."""

    PASS = "PASS"
    VIOLATION = "VIOLATION"
    NEEDS_REVIEW = "NEEDS_REVIEW"


class Severity(StrEnum):
    """Policy impact level."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class EvidenceSpan(BaseModel):
    """Evidence location in a transcript event."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    seq: int = Field(ge=0)
    start: int = Field(ge=0)
    end: int = Field(ge=0)
    excerpt: str = Field(max_length=500)


class Violation(BaseModel):
    """One invariant breach with evidence and confidence."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    rule_id: str
    severity: Severity
    message: str
    evidence: list[EvidenceSpan] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)


class Verdict(BaseModel):
    """Immutable completed call verdict."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    verdict_id: str
    call_id: str
    status: VerdictStatus
    violations: list[Violation] = Field(default_factory=list)
    policy_version: str
    policy_hash: str
    evaluated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    latency_ms: float = Field(ge=0)
