"""Monitor contract and shared evidence construction."""

from abc import ABC, abstractmethod
from typing import Any, Protocol

from yubiverify.domain.events import CallEvent, CallRecord
from yubiverify.domain.verdicts import EvidenceSpan, Severity, Violation


class Monitor(Protocol):
    """Pure rule monitor interface."""

    def evaluate(
        self,
        call: CallRecord,
        rule: dict[str, Any],
        lexicons: dict[str, list[str]],
        context: dict[str, Any],
    ) -> list[Violation]:
        """Evaluate a complete immutable call against one configured rule."""

    def init_state(self) -> tuple[CallEvent, ...]:
        """Create an empty immutable event state."""

    def on_event(
        self, state: tuple[CallEvent, ...], event: CallEvent
    ) -> tuple[tuple[CallEvent, ...], list[Violation]]:
        """Fold one event into state and return current violations."""

    def on_end(self, state: tuple[CallEvent, ...]) -> list[Violation]:
        """Return final violations when a call completes."""


class StatefulMonitor(ABC):
    """Shared pure streaming adapter for invariant-specific evaluators."""

    def __init__(self) -> None:
        """Initialize an unbound monitor; bind is evaluation-local."""
        self._call: CallRecord | None = None
        self._rule: dict[str, Any] | None = None
        self._lexicons: dict[str, list[str]] = {}
        self._context: dict[str, Any] = {}

    def bind(
        self,
        call: CallRecord,
        rule: dict[str, Any],
        lexicons: dict[str, list[str]],
        context: dict[str, Any],
    ) -> None:
        """Bind immutable metadata for one call evaluation."""
        self._call = call.model_copy(update={"events": [call.events[0]]})
        self._rule = rule
        self._lexicons = lexicons
        self._context = context

    def init_state(self) -> tuple[CallEvent, ...]:
        """Return a fresh immutable empty state."""
        return ()

    def on_event(
        self, state: tuple[CallEvent, ...], event: CallEvent
    ) -> tuple[tuple[CallEvent, ...], list[Violation]]:
        """Append one event and evaluate the observed prefix deterministically."""
        next_state = (*state, event)
        return next_state, self._evaluate_state(next_state)

    def on_end(self, state: tuple[CallEvent, ...]) -> list[Violation]:
        """Run terminal checks on the observed trace."""
        return self._evaluate_state(state)

    def _evaluate_state(self, state: tuple[CallEvent, ...]) -> list[Violation]:
        """Build an immutable partial call and invoke the rule implementation."""
        if self._call is None or self._rule is None or not state:
            return []
        partial = self._call.model_copy(update={"events": list(state)})
        return self.evaluate(partial, self._rule, self._lexicons, self._context)

    @abstractmethod
    def evaluate(
        self,
        call: CallRecord,
        rule: dict[str, Any],
        lexicons: dict[str, list[str]],
        context: dict[str, Any],
    ) -> list[Violation]:
        """Evaluate a complete immutable call; implemented by each monitor."""
        ...


def violation(
    rule: dict[str, Any], message: str, events: list[Any], confidence: float = 1.0
) -> Violation:
    """Construct a violation with evidence drawn from the supplied events."""
    evidence = [
        EvidenceSpan(seq=event.seq, start=0, end=len(event.text), excerpt=event.text[:500])
        for event in events
    ]
    return Violation(
        rule_id=rule["id"],
        severity=Severity(rule["severity"]),
        message=message,
        evidence=evidence,
        confidence=min(max(confidence, 0.0), 1.0),
    )
