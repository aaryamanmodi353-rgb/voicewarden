"""Storage repository interface."""

from collections.abc import Sequence
from typing import Any, Protocol

from yubiverify.domain.events import CallEvent, CallRecord
from yubiverify.domain.verdicts import Verdict


class Repository(Protocol):
    """Persistence operations required by the application services."""

    async def initialize(self) -> None: ...

    async def save_call(self, call: CallRecord, policy: dict[str, Any]) -> None: ...

    async def append_event(self, event: CallEvent) -> bool: ...

    async def load_call(self, call_id: str) -> CallRecord | None: ...

    async def put_verdict(self, verdict: Verdict) -> Verdict: ...

    async def get_verdict(self, call_id: str) -> Verdict | None: ...

    async def pending_calls(self) -> Sequence[tuple[str, dict[str, Any]]]: ...
