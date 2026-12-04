"""Cross-call attempt counts and do-not-call membership."""

from pathlib import Path

from yubiverify.storage.sqlite_repo import SqliteRepository


class CrossCallIndex:
    """Provide O(1) DNC membership and repository-backed daily counts."""

    def __init__(self, repo: SqliteRepository, dnc_path: Path) -> None:
        """Load normalized hashes into an immutable membership set."""
        self.repo = repo
        self.dnc_hashes = frozenset(
            line.strip()
            for line in dnc_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        )

    async def context(
        self, phone_hash: str, timezone_name: str, started_at: object
    ) -> dict[str, object]:
        """Build pure monitor context from cross-call state."""
        count = await self.repo.attempts_today(phone_hash, timezone_name, started_at)
        return {"dnc_hashes": self.dnc_hashes, "attempts_today": count}
