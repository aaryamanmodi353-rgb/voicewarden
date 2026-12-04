"""Verdict persistence and query methods for the SQLite repository."""

import json
from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from yubiverify.domain.errors import NotFoundError
from yubiverify.domain.verdicts import Verdict, VerdictStatus
from yubiverify.ledger.chain import ZERO_HASH, next_hash
from yubiverify.storage.models import CallRow, LedgerRow, ReviewRow, VerdictRow, ViolationRow


class SqliteVerdictMixin:
    """Store canonical verdicts and expose violation and attempt queries."""

    async def put_verdict(self, verdict: Verdict) -> Verdict:
        """Write verdict, violations, review item, and ledger entry atomically."""
        try:
            async with self.sessions.begin() as session:
                existing = await session.scalar(
                    select(VerdictRow).where(VerdictRow.call_id == verdict.call_id)
                )
                if existing:
                    return Verdict.model_validate_json(existing.payload_json)
                payload = self._dump(verdict)
                session.add(
                    VerdictRow(
                        verdict_id=verdict.verdict_id,
                        call_id=verdict.call_id,
                        status=verdict.status.value,
                        policy_version=verdict.policy_version,
                        policy_hash=verdict.policy_hash,
                        evaluated_at=verdict.evaluated_at.isoformat(),
                        latency_ms=verdict.latency_ms,
                        payload_json=payload,
                    )
                )
                call = await session.get(CallRow, verdict.call_id)
                if call is None:
                    raise NotFoundError(f"call not found: {verdict.call_id}")
                for item in verdict.violations:
                    session.add(
                        ViolationRow(
                            call_id=verdict.call_id,
                            verdict_id=verdict.verdict_id,
                            rule_id=item.rule_id,
                            severity=item.severity.value,
                            agent_id=call.agent_id,
                            campaign_id=call.campaign_id,
                            evaluated_at=verdict.evaluated_at.isoformat(),
                            payload_json=self._dump(item),
                        )
                    )
                if verdict.status == VerdictStatus.NEEDS_REVIEW:
                    session.add(
                        ReviewRow(
                            verdict_id=verdict.verdict_id,
                            state="OPEN",
                            updated_at=datetime.now(UTC).isoformat(),
                        )
                    )
                prior = await session.scalar(
                    select(LedgerRow).order_by(LedgerRow.index.desc()).limit(1)
                )
                previous = prior.entry_hash if prior else ZERO_HASH
                entry = next_hash(previous, payload, verdict.policy_hash)
                session.add(
                    LedgerRow(
                        verdict_id=verdict.verdict_id,
                        prev_hash=previous,
                        entry_hash=entry,
                        policy_hash=verdict.policy_hash,
                        payload_json=payload,
                    )
                )
                return verdict
        except IntegrityError:
            found = await self.get_verdict(verdict.call_id)
            if found:
                return found
            raise

    async def get_verdict(self, call_id: str) -> Verdict | None:
        """Read the canonical verdict for one call."""
        async with self.sessions() as session:
            row = await session.scalar(select(VerdictRow).where(VerdictRow.call_id == call_id))
            return Verdict.model_validate_json(row.payload_json) if row else None

    async def list_violations(
        self, filters: dict[str, Any], limit: int = 100
    ) -> list[dict[str, Any]]:
        """Filter and cursor-page violation records by prompt-specified dimensions."""
        async with self.sessions() as session:
            query = select(ViolationRow).order_by(ViolationRow.id).limit(max(1, min(limit, 500)))
            for key, column in (
                ("rule", ViolationRow.rule_id),
                ("severity", ViolationRow.severity),
                ("agent", ViolationRow.agent_id),
                ("campaign", ViolationRow.campaign_id),
            ):
                if filters.get(key):
                    query = query.where(column == filters[key])
            if filters.get("since"):
                query = query.where(ViolationRow.evaluated_at >= filters["since"].isoformat())
            if filters.get("until"):
                query = query.where(ViolationRow.evaluated_at <= filters["until"].isoformat())
            if filters.get("cursor"):
                query = query.where(ViolationRow.id > int(filters["cursor"]))
            rows = (await session.scalars(query)).all()
            return [
                {
                    "id": row.id,
                    "call_id": row.call_id,
                    "verdict_id": row.verdict_id,
                    "evaluated_at": row.evaluated_at,
                    "payload": json.loads(row.payload_json),
                }
                for row in rows
            ]

    async def attempts_today(self, phone_hash: str, local_timezone: str, instant: datetime) -> int:
        """Count prior persisted calls for the number on its local calendar date."""
        local_date = instant.astimezone(ZoneInfo(local_timezone)).date()
        async with self.sessions() as session:
            rows = (
                await session.scalars(
                    select(CallRow.started_at).where(CallRow.phone_hash == phone_hash)
                )
            ).all()
            return sum(
                datetime.fromisoformat(value).astimezone(ZoneInfo(local_timezone)).date()
                == local_date
                and datetime.fromisoformat(value).astimezone(UTC) <= instant.astimezone(UTC)
                for value in rows
            )
