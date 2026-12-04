"""Bounded cache for judge decisions."""

import hashlib
import json
from collections import OrderedDict


class JudgeCache:
    """LRU cache keyed by normalized text, rule, and policy hash."""

    def __init__(self, capacity: int = 2048) -> None:
        """Create an app-scoped cache with a positive capacity."""
        self.capacity = max(1, capacity)
        self._values: OrderedDict[str, bool | None] = OrderedDict()

    @staticmethod
    def key(text: str, rule_id: str, policy_hash: str) -> str:
        """Compute a stable privacy-preserving lookup key."""
        payload = json.dumps(
            [text, rule_id, policy_hash], separators=(",", ":"), ensure_ascii=False
        )
        return hashlib.sha256(payload.encode()).hexdigest()

    def get(self, key: str) -> tuple[bool, bool | None]:
        """Return cache hit and value, refreshing recency on hit."""
        if key not in self._values:
            return False, None
        self._values.move_to_end(key)
        return True, self._values[key]

    def put(self, key: str, value: bool | None) -> None:
        """Insert a decision and evict least-recently used entries."""
        self._values[key] = value
        self._values.move_to_end(key)
        while len(self._values) > self.capacity:
            self._values.popitem(last=False)
