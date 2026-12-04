"""Async SQLite WAL repository implementation."""

import json
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from yubiverify.domain.errors import DuplicateEventError, NotFoundError
from yubiverify.domain.events import CallEvent, CallRecord
from yubiverify.engine.monitors.pii_leak import redact_text
from yubiverify.ledger.chain import canonical_json
from yubiverify.storage.migrations import migrate
from yubiverify.storage.models import (
    CallRow,
    EventRow,
    PolicyVersionRow,
    VerdictRow,
)
from yubiverify.storage.sqlite_repo_ledger import SqliteLedgerMixin
from yubiverify.storage.sqlite_repo_metrics import SqliteMetricsMixin
from yubiverify.storage.sqlite_repo_review import SqliteReviewMixin
from yubiverify.storage.sqlite_repo_verdicts import SqliteVerdictMixin


class SqliteRepository(
    SqliteVerdictMixin, SqliteReviewMixin, SqliteLedgerMixin, SqliteMetricsMixin
):
    """Store redacted call data and verdicts using async SQLAlchemy."""

    def __init__(self, database_url: str) -> None:
        """Create an app-scoped async engine and session factory."""
        self.engine = create_async_engine(
            database_url, connect_args={"timeout": 30} if database_url.startswith("sqlite") else {}
        )
        self.sessions = async_sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)

    async def initialize(self) -> None:
        """Create tables and persist configured WAL mode."""
        await migrate(self.engine)

    async def check_ready(self) -> None:
        """Execute a lightweight database query for readiness checks."""
        async with self.engine.connect() as connection:
            await connection.exec_driver_sql("SELECT 1")

    async def close(self) -> None:
        """Dispose the async connection pool."""
        await self.engine.dispose()

    @staticmethod
    def _safe_event(event: CallEvent) -> CallEvent:
        """Redact PII before transcript persistence while retaining a detection marker."""
        safe_text = redact_text(event.text)
        metadata = dict(event.metadata)
        if safe_text != event.text:
            metadata["pii_detected"] = True
        return event.model_copy(update={"text": safe_text, "metadata": metadata})

    @staticmethod
    def _dump(value: Any) -> str:
        """Serialize a Pydantic or JSON value canonically."""
        if hasattr(value, "model_dump"):
            value = value.model_dump(mode="json")
        return canonical_json(value)

    async def save_call(self, call: CallRecord, policy: dict[str, Any]) -> None:
        """Persist call metadata, captured policy, and redacted events idempotently."""
        async with self.sessions.begin() as session:
            existing = await session.get(CallRow, call.call_id)
            policy_json = self._dump(policy)
            if existing is None:
                session.add(
                    CallRow(
                        call_id=call.call_id,
                        phone_hash=call.phone_hash,
                        callee_timezone=call.callee_timezone,
                        started_at=call.started_at.isoformat(),
                        agent_id=call.agent_id,
                        campaign_id=call.campaign_id,
                        policy_version=policy["version"],
                        policy_hash=policy["policy_hash"],
                        policy_json=policy_json,
                        complete=any(e.event_type.value == "call_ended" for e in call.events),
                    )
                )
                if await session.get(PolicyVersionRow, policy["policy_hash"]) is None:
                    session.add(
                        PolicyVersionRow(
                            policy_hash=policy["policy_hash"],
                            version=policy["version"],
                            payload_json=policy_json,
                            created_at=datetime.now(UTC).isoformat(),
                        )
                    )
            elif existing.policy_hash != policy["policy_hash"]:
                # An accepted call always retains the policy snapshot from its first delivery.
                policy_json = existing.policy_json
            if existing and (
                existing.phone_hash,
                existing.callee_timezone,
                existing.agent_id,
                existing.campaign_id,
            ) != (call.phone_hash, call.callee_timezone, call.agent_id, call.campaign_id):
                raise DuplicateEventError(f"call metadata conflicts for {call.call_id}")
            for event in call.canonical_events():
                safe = self._safe_event(event)
                current = await session.scalar(
                    select(EventRow).where(
                        and_(EventRow.call_id == call.call_id, EventRow.seq == event.seq)
                    )
                )
                payload = self._dump(safe)
                if current and current.payload_json != payload:
                    raise DuplicateEventError(
                        f"conflicting event for {call.call_id} sequence {event.seq}"
                    )
                if current is None:
                    session.add(EventRow(call_id=call.call_id, seq=event.seq, payload_json=payload))

    async def append_event(self, event: CallEvent) -> bool:
        """Persist one redacted event; return false for identical replay."""
        async with self.sessions.begin() as session:
            call = await session.get(CallRow, event.call_id)
            if call is None:
                raise NotFoundError(f"call metadata not registered: {event.call_id}")
            safe = self._safe_event(event)
            payload = self._dump(safe)
            current = await session.scalar(
                select(EventRow).where(
                    and_(EventRow.call_id == event.call_id, EventRow.seq == event.seq)
                )
            )
            if current:
                if current.payload_json != payload:
                    raise DuplicateEventError(
                        f"conflicting event for {event.call_id} sequence {event.seq}"
                    )
                return False
            if await session.scalar(
                select(VerdictRow.verdict_id).where(VerdictRow.call_id == event.call_id)
            ):
                from yubiverify.domain.errors import DomainError

                error = DomainError("a terminal call verdict cannot accept new events")
                error.status_code = 409
                error.code = "call_already_finalized"
                raise error
            session.add(EventRow(call_id=event.call_id, seq=event.seq, payload_json=payload))
            if event.event_type.value == "call_ended":
                call.complete = True
            return True

    async def load_call(self, call_id: str) -> CallRecord | None:
        """Load a call with redacted ordered event payloads."""
        async with self.sessions() as session:
            row = await session.get(CallRow, call_id)
            if row is None:
                return None
            rows = (
                await session.scalars(
                    select(EventRow).where(EventRow.call_id == call_id).order_by(EventRow.seq)
                )
            ).all()
            return CallRecord(
                call_id=row.call_id,
                phone_hash=row.phone_hash,
                callee_timezone=row.callee_timezone,
                started_at=datetime.fromisoformat(row.started_at),
                agent_id=row.agent_id,
                campaign_id=row.campaign_id,
                events=[CallEvent.model_validate_json(item.payload_json) for item in rows],
            )

    async def call_policy(self, call_id: str) -> dict[str, Any] | None:
        """Return the policy snapshot captured when the call was accepted."""
        async with self.sessions() as session:
            row = await session.get(CallRow, call_id)
            return json.loads(row.policy_json) if row else None

    async def max_event_seq(self, call_id: str) -> int | None:
        """Return the highest accepted event sequence for a call."""
        async with self.sessions() as session:
            value = await session.scalar(
                select(func.max(EventRow.seq)).where(EventRow.call_id == call_id)
            )
            return int(value) if value is not None else None

    async def pending_calls(self) -> list[tuple[str, dict[str, Any]]]:
        """List calls without a terminal verdict for crash-safe replay."""
        async with self.sessions() as session:
            rows = (
                await session.execute(
                    select(CallRow.call_id, CallRow.policy_json)
                    .outerjoin(VerdictRow, CallRow.call_id == VerdictRow.call_id)
                    .where(VerdictRow.call_id.is_(None))
                    .order_by(CallRow.started_at)
                )
            ).all()
            return [(call_id, json.loads(policy_json)) for call_id, policy_json in rows]
