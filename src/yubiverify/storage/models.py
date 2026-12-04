"""SQLAlchemy schema for calls, verdicts, review, policies, canaries, and ledger."""

from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative metadata base."""


class CallRow(Base):
    """Call metadata and the policy snapshot captured at acceptance."""

    __tablename__ = "calls"

    call_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    phone_hash: Mapped[str] = mapped_column(String(128), index=True)
    callee_timezone: Mapped[str] = mapped_column(String(64))
    started_at: Mapped[str] = mapped_column(String(40), index=True)
    agent_id: Mapped[str] = mapped_column(String(128), index=True)
    campaign_id: Mapped[str] = mapped_column(String(128), index=True)
    policy_version: Mapped[str] = mapped_column(String(64))
    policy_hash: Mapped[str] = mapped_column(String(64))
    policy_json: Mapped[str] = mapped_column(Text)
    complete: Mapped[bool] = mapped_column(Boolean, default=False)


class EventRow(Base):
    """Idempotently stored redacted call event."""

    __tablename__ = "events"
    __table_args__ = (UniqueConstraint("call_id", "seq", name="uq_event_call_seq"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    call_id: Mapped[str] = mapped_column(ForeignKey("calls.call_id"), index=True)
    seq: Mapped[int] = mapped_column(Integer)
    payload_json: Mapped[str] = mapped_column(Text)


class VerdictRow(Base):
    """Exactly one canonical terminal verdict per call."""

    __tablename__ = "verdicts"

    verdict_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    call_id: Mapped[str] = mapped_column(ForeignKey("calls.call_id"), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(20), index=True)
    policy_version: Mapped[str] = mapped_column(String(64))
    policy_hash: Mapped[str] = mapped_column(String(64))
    evaluated_at: Mapped[str] = mapped_column(String(40), index=True)
    latency_ms: Mapped[float] = mapped_column(Float)
    payload_json: Mapped[str] = mapped_column(Text)


class ViolationRow(Base):
    """Queryable violation index with full verdict payload retained."""

    __tablename__ = "violations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    call_id: Mapped[str] = mapped_column(String(128), index=True)
    verdict_id: Mapped[str] = mapped_column(ForeignKey("verdicts.verdict_id"), index=True)
    rule_id: Mapped[str] = mapped_column(String(32), index=True)
    severity: Mapped[str] = mapped_column(String(16), index=True)
    agent_id: Mapped[str] = mapped_column(String(128), index=True)
    campaign_id: Mapped[str] = mapped_column(String(128), index=True)
    evaluated_at: Mapped[str] = mapped_column(String(40), index=True)
    payload_json: Mapped[str] = mapped_column(Text)


class ReviewRow(Base):
    """Tier-3 review state and reviewer resolution label."""

    __tablename__ = "review_queue"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    verdict_id: Mapped[str] = mapped_column(
        ForeignKey("verdicts.verdict_id"), unique=True, index=True
    )
    state: Mapped[str] = mapped_column(String(16), default="OPEN", index=True)
    claimed_by: Mapped[str | None] = mapped_column(String(128))
    label: Mapped[str | None] = mapped_column(String(16))
    note: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[str] = mapped_column(String(40))


class LedgerRow(Base):
    """Append-only verification hash-chain entry."""

    __tablename__ = "ledger"

    index: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    verdict_id: Mapped[str] = mapped_column(ForeignKey("verdicts.verdict_id"), unique=True)
    prev_hash: Mapped[str] = mapped_column(String(64))
    entry_hash: Mapped[str] = mapped_column(String(64))
    policy_hash: Mapped[str] = mapped_column(String(64))
    payload_json: Mapped[str] = mapped_column(Text)


class CanaryResultRow(Base):
    """Expected and detected rule for a synthetic canary."""

    __tablename__ = "canary_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    expected_rule: Mapped[str] = mapped_column(String(32), index=True)
    detected_rule: Mapped[str | None] = mapped_column(String(32), index=True)
    passed: Mapped[bool] = mapped_column(Boolean, index=True)
    created_at: Mapped[str] = mapped_column(String(40), index=True)


class PolicyVersionRow(Base):
    """Immutable policy version history."""

    __tablename__ = "policy_versions"

    policy_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    version: Mapped[str] = mapped_column(String(64), index=True)
    payload_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(String(40))
