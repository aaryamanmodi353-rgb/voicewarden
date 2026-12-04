"""Human review queue service."""

from typing import Any

from yubiverify.storage.sqlite_repo import SqliteRepository


class ReviewQueue:
    """Expose list, claim, and resolve operations over repository state."""

    def __init__(self, repository: SqliteRepository) -> None:
        """Bind the repository implementation."""
        self.repository = repository

    async def list(self, limit: int = 100) -> list[dict[str, Any]]:
        """List open and claimed reviews."""
        return await self.repository.pending_review(limit)

    async def claim(self, review_id: int, reviewer: str) -> bool:
        """Claim an open review item."""
        return await self.repository.claim_review(review_id, reviewer)

    async def resolve(self, review_id: int, label: str, note: str | None = None) -> bool:
        """Resolve a claimed review with a binary ground-truth label."""
        return await self.repository.resolve_review(review_id, label, note)
