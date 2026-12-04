"""Atomically replace the active policy snapshot."""

import asyncio
import copy
from pathlib import Path
from typing import Any

from yubiverify.policy.loader import load_policy


class PolicyManager:
    """Hold immutable-by-convention policy snapshots for in-flight calls."""

    def __init__(self, path: Path, schema_path: Path | None = None) -> None:
        """Load the initial valid policy."""
        self.path = path
        self.schema_path = schema_path
        self._lock = asyncio.Lock()
        self._current = load_policy(path, schema_path)

    def snapshot(self) -> dict[str, Any]:
        """Return the current policy snapshot for one evaluation."""
        return copy.deepcopy(self._current)

    async def reload(self) -> dict[str, Any]:
        """Validate a replacement before an atomic reference swap."""
        candidate = await asyncio.to_thread(load_policy, self.path, self.schema_path)
        async with self._lock:
            self._current = candidate
        return candidate
