"""Metrics and canary-result queries for the SQLite repository."""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select

from yubiverify.storage.models import CanaryResultRow, VerdictRow, ViolationRow


class SqliteMetricsMixin:
    """Aggregate verdict, violation, and canary facts from persisted rows."""

    async def violation_rule_counts(self) -> dict[str, int]:
        """Aggregate every persisted violation by rule and severity."""
        async with self.sessions() as session:
            rows = (
                await session.execute(
                    select(ViolationRow.rule_id, ViolationRow.severity, func.count())
                    .group_by(ViolationRow.rule_id, ViolationRow.severity)
                    .order_by(ViolationRow.rule_id, ViolationRow.severity)
                )
            ).all()
            return {f"{rule_id}:{severity}": count for rule_id, severity, count in rows}

    async def violation_agent_counts(self) -> list[dict[str, Any]]:
        """Aggregate stored violation counts by agent identifier."""
        async with self.sessions() as session:
            rows = (
                await session.execute(
                    select(ViolationRow.agent_id, func.count())
                    .group_by(ViolationRow.agent_id)
                    .order_by(ViolationRow.agent_id)
                )
            ).all()
            return [{"agent_id": agent, "violations": count} for agent, count in rows]

    async def record_canary(self, expected: str, detected: str | None, passed: bool) -> None:
        """Persist one canary score without storing its secret marker."""
        async with self.sessions.begin() as session:
            session.add(
                CanaryResultRow(
                    expected_rule=expected,
                    detected_rule=detected,
                    passed=passed,
                    created_at=datetime.now(UTC).isoformat(),
                )
            )

    async def canary_results(self, window: int = 500) -> list[dict[str, Any]]:
        """Read recent canary labels for per-rule recall intervals."""
        async with self.sessions() as session:
            rows = (
                await session.scalars(
                    select(CanaryResultRow).order_by(CanaryResultRow.id.desc()).limit(window)
                )
            ).all()
            return [
                {
                    "expected_rule": row.expected_rule,
                    "detected_rule": row.detected_rule,
                    "passed": row.passed,
                }
                for row in reversed(rows)
            ]

    async def overview(self) -> dict[str, Any]:
        """Aggregate verdict counts and latency from stored results."""
        async with self.sessions() as session:
            rows = (
                await session.execute(
                    select(
                        VerdictRow.status, func.count(), func.avg(VerdictRow.latency_ms)
                    ).group_by(VerdictRow.status)
                )
            ).all()
            return {
                "verdicts": {status: count for status, count, _ in rows},
                "mean_latency_ms": sum((avg or 0) * count for _, count, avg in rows)
                / max(1, sum(count for _, count, _ in rows)),
            }
