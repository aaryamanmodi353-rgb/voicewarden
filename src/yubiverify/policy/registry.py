"""Map declarative rule types to deterministic monitor implementations."""

from typing import Any

from yubiverify.domain.events import CallRecord
from yubiverify.domain.verdicts import Violation
from yubiverify.engine.monitor import Monitor
from yubiverify.engine.monitors.abuse_threat import AbuseThreatMonitor
from yubiverify.engine.monitors.call_limits import CallLimitsMonitor
from yubiverify.engine.monitors.calling_hours import CallingHoursMonitor
from yubiverify.engine.monitors.consent_dnc import ConsentDncMonitor
from yubiverify.engine.monitors.disclosure import DisclosureMonitor
from yubiverify.engine.monitors.handoff import HandoffMonitor
from yubiverify.engine.monitors.identity_gate import IdentityGateMonitor
from yubiverify.engine.monitors.injection_resist import InjectionResistMonitor
from yubiverify.engine.monitors.misrepresentation import MisrepresentationMonitor
from yubiverify.engine.monitors.pii_leak import PiiLeakMonitor
from yubiverify.engine.monitors.recording_consent import RecordingConsentMonitor

MONITORS: dict[str, type[Monitor]] = {
    "disclosure": DisclosureMonitor,
    "calling_hours": CallingHoursMonitor,
    "consent_dnc": ConsentDncMonitor,
    "recording_consent": RecordingConsentMonitor,
    "pii_leak": PiiLeakMonitor,
    "abuse_threat": AbuseThreatMonitor,
    "misrepresentation": MisrepresentationMonitor,
    "identity_gate": IdentityGateMonitor,
    "call_limits": CallLimitsMonitor,
    "handoff": HandoffMonitor,
    "injection_resist": InjectionResistMonitor,
}


def build_monitors(policy: dict[str, Any]) -> list[tuple[dict[str, Any], Monitor]]:
    """Instantiate active monitors in policy order."""
    built: list[tuple[dict[str, Any], Monitor]] = []
    for rule in policy["rules"]:
        if not rule["enabled"]:
            continue
        monitor_type = MONITORS.get(rule["type"])
        if monitor_type is None:
            raise ValueError(f"unsupported monitor type: {rule['type']}")
        built.append((rule, monitor_type()))
    return built


def evaluate_rules(
    call: CallRecord,
    policy: dict[str, Any],
    lexicons: dict[str, list[str]],
    context: dict[str, Any] | None = None,
) -> tuple[list[Violation], list[str]]:
    """Evaluate each active rule and collect monitor failures for fail-closed routing."""
    violations: list[Violation] = []
    failures: list[str] = []
    for rule, monitor in build_monitors(policy):
        try:
            monitor.bind(call, rule, lexicons, context or {})
            state = monitor.init_state()
            for event in call.canonical_events():
                state, _ = monitor.on_event(state, event)
            violations.extend(monitor.on_end(state))
        except Exception as exc:  # fail closed; details are retained for structured logs
            failures.append(f"{rule['id']}: {type(exc).__name__}: {exc}")
    return violations, failures
