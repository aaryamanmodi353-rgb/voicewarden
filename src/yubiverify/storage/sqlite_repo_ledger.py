"""Ledger, receipt, and immutable policy-history queries."""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select

from yubiverify.storage.models import LedgerRow, PolicyVersionRow, VerdictRow


class SqliteLedgerMixin:
    """Read ledger entries and receipts and persist policy snapshots."""

    async def ledger_entries(self) -> list[dict[str, Any]]:
        """Return ordered chain fields for full integrity verification."""
        async with self.sessions() as session:
            rows = (await session.scalars(select(LedgerRow).order_by(LedgerRow.index))).all()
            return [
                {
                    "verdict_id": row.verdict_id,
                    "prev_hash": row.prev_hash,
                    "entry_hash": row.entry_hash,
                    "policy_hash": row.policy_hash,
                    "payload_json": row.payload_json,
                }
                for row in rows
            ]

    async def receipt(self, verdict_id: str) -> dict[str, Any] | None:
        """Read the public receipt associated with a verdict."""
        async with self.sessions() as session:
            row = await session.scalar(select(LedgerRow).where(LedgerRow.verdict_id == verdict_id))
            if row is None:
                return None
            verdict = await session.get(VerdictRow, verdict_id)
            if verdict is None:
                return None
            return {
                "verdict_id": verdict_id,
                "index": row.index,
                "hash": row.entry_hash,
                "previous_hash": row.prev_hash,
                "policy_version": verdict.policy_version,
                "policy_hash": row.policy_hash,
                "timestamp": verdict.evaluated_at,
            }

    async def save_policy(self, policy: dict[str, Any]) -> None:
        """Persist an immutable policy snapshot once per content hash."""
        async with self.sessions.begin() as session:
            if await session.get(PolicyVersionRow, policy["policy_hash"]) is None:
                session.add(
                    PolicyVersionRow(
                        policy_hash=policy["policy_hash"],
                        version=policy["version"],
                        payload_json=self._dump(policy),
                        created_at=datetime.now(UTC).isoformat(),
                    )
                )
