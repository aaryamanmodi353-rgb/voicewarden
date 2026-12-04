"""Human-review queue persistence methods for the SQLite repository."""

import json
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select, update

from yubiverify.storage.models import ReviewRow, VerdictRow


class SqliteReviewMixin:
    """List, claim, resolve, and report review decisions."""

    async def pending_review(self, limit: int = 100) -> list[dict[str, Any]]:
        """List open or claimed Tier-3 review entries."""
        async with self.sessions() as session:
            rows = (
                await session.execute(
                    select(ReviewRow, VerdictRow)
                    .join(VerdictRow)
                    .where(ReviewRow.state.in_(["OPEN", "CLAIMED"]))
                    .order_by(ReviewRow.id)
                    .limit(limit)
                )
            ).all()
            return [
                {
                    "review_id": review.id,
                    "state": review.state,
                    "claimed_by": review.claimed_by,
                    "verdict": json.loads(verdict.payload_json),
                }
                for review, verdict in rows
            ]

    async def claim_review(self, review_id: int, reviewer: str) -> bool:
        """Atomically claim an open review item."""
        async with self.sessions.begin() as session:
            result = await session.execute(
                update(ReviewRow)
                .where(ReviewRow.id == review_id, ReviewRow.state == "OPEN")
                .values(
                    state="CLAIMED", claimed_by=reviewer, updated_at=datetime.now(UTC).isoformat()
                )
            )
            return result.rowcount == 1

    async def resolve_review(self, review_id: int, label: str, note: str | None) -> bool:
        """Resolve a claimed review item with a ground-truth label."""
        async with self.sessions.begin() as session:
            result = await session.execute(
                update(ReviewRow)
                .where(ReviewRow.id == review_id, ReviewRow.state == "CLAIMED")
                .values(
                    state="RESOLVED",
                    label=label,
                    note=note,
                    updated_at=datetime.now(UTC).isoformat(),
                )
            )
            return result.rowcount == 1

    async def review_labels(self) -> list[dict[str, str]]:
        """Return resolved human labels for precision and calibration metrics."""
        async with self.sessions() as session:
            rows = (
                await session.execute(
                    select(ReviewRow, VerdictRow)
                    .join(VerdictRow)
                    .where(ReviewRow.state == "RESOLVED")
                )
            ).all()
            return [
                {
                    "label": review.label or "",
                    "status": verdict.status,
                    "payload": verdict.payload_json,
                }
                for review, verdict in rows
            ]
