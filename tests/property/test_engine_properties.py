"""Hypothesis properties for deterministic engine behavior."""

from datetime import timedelta

from hypothesis import given
from hypothesis import strategies as st

from tests.conftest import ROOT, context_for
from yubiverify.canary.injector import CanaryInjector
from yubiverify.domain.events import CallEvent, EventType, Speaker
from yubiverify.ledger.chain import ZERO_HASH, canonical_json, next_hash
from yubiverify.ledger.verify import verify_entries
from yubiverify.policy.registry import MONITORS, evaluate_rules
from yubiverify.shrinker.ddmin import minimize
from yubiverify.synth.generator import RULES, CallGenerator


@given(
    texts=st.lists(
        st.text(alphabet="abcdefghijklmnopqrstuvwxyz ", max_size=40), min_size=1, max_size=20
    )
)
def test_streaming_and_batch_monitor_evaluation_are_equal(texts, policy, lexicons):
    """Folding events incrementally yields the same final output as batch evaluation."""
    generator = CallGenerator(ROOT / "data/paraphrase_banks/tune.json", seed=101)
    call = generator.clean()
    events = list(call.events)
    next_seq = max(event.seq for event in events) + 1
    for offset, text in enumerate(texts):
        events.append(
            CallEvent(
                call_id=call.call_id,
                seq=next_seq + offset,
                timestamp=call.started_at + timedelta(seconds=next_seq + offset),
                event_type=EventType.UTTERANCE,
                speaker=Speaker.CALLER,
                text=text,
            )
        )
    call = call.model_copy(update={"events": events})
    batch, failures = evaluate_rules(call, policy, lexicons, {})
    assert not failures
    rule = next(rule for rule in policy["rules"] if rule["id"] == "INV-006")
    monitor = MONITORS[rule["type"]]()
    monitor.bind(call, rule, lexicons, {})
    state = monitor.init_state()
    for event in call.canonical_events():
        state, _ = monitor.on_event(state, event)
    streamed = monitor.on_end(state)
    assert {item.rule_id for item in streamed} == {
        item.rule_id for item in batch if item.rule_id == "INV-006"
    }


@given(
    values=st.lists(st.integers(min_value=0, max_value=100), min_size=1, max_size=40),
    trigger=st.integers(min_value=0, max_value=40),
)
def test_shrinker_preserves_violation_and_is_one_minimal(values, trigger):
    """Delta debugging retains a trigger and removing any item makes it pass."""
    trace = values + [trigger]
    minimized = minimize(trace, lambda items: trigger in items)
    assert trigger in minimized
    assert all(
        trigger not in minimized[:index] + minimized[index + 1 :] for index in range(len(minimized))
    )


@given(texts=st.lists(st.text(alphabet="abc xyz", max_size=30), min_size=1, max_size=20))
def test_irrelevant_clean_utterance_does_not_create_agent_abuse(texts, policy, lexicons):
    """Adding unrelated caller speech cannot create an agent abuse violation."""
    call = CallGenerator(ROOT / "data/paraphrase_banks/tune.json", seed=202).clean()
    base, _ = evaluate_rules(call, policy, lexicons, {})
    seq = max(event.seq for event in call.events) + 1
    event = CallEvent(
        call_id=call.call_id,
        seq=seq,
        timestamp=call.started_at + timedelta(seconds=seq),
        event_type=EventType.UTTERANCE,
        speaker=Speaker.CALLER,
        text=" ".join(texts),
    )
    extended, _ = evaluate_rules(
        call.model_copy(update={"events": [*call.events, event]}), policy, lexicons, {}
    )
    assert "INV-006" not in {v.rule_id for v in base}
    assert "INV-006" not in {v.rule_id for v in extended}


@given(st.lists(st.integers(min_value=1, max_value=100), min_size=1, max_size=100))
def test_ledger_hash_chain_detects_single_byte_mutation(values):
    """Any altered payload breaks verification at its exact entry."""
    entries = []
    previous = ZERO_HASH
    for index, value in enumerate(values):
        payload = canonical_json({"index": index, "value": value})
        policy_hash = "b" * 64
        current = next_hash(previous, payload, policy_hash)
        entries.append(
            {
                "prev_hash": previous,
                "entry_hash": current,
                "policy_hash": policy_hash,
                "payload_json": payload,
            }
        )
        previous = current
    assert verify_entries(entries)["valid"]
    target = len(entries) // 2
    entries[target]["payload_json"] += " "
    assert verify_entries(entries)["first_broken_index"] == target


@given(rule_id=st.sampled_from(RULES))
def test_inserting_known_violation_detects_expected_rule(rule_id, policy, lexicons):
    """Each generated mutation into a clean call yields its corresponding rule."""
    generator = CallGenerator(ROOT / "data/paraphrase_banks/tune.json", seed=303)
    violations, failures = evaluate_rules(
        generator.violating(rule_id), policy, lexicons, context_for(rule_id)
    )
    assert not failures
    assert rule_id in {item.rule_id for item in violations}


@given(sample=st.integers(min_value=1, max_value=20))
def test_canary_rate_is_enforced(sample):
    """A sample outside the configured canary fraction is not generated."""
    generator = CallGenerator(ROOT / "data/paraphrase_banks/tune.json", seed=404)
    case = CanaryInjector(rate=0.01, secret=b"fixed").create(
        generator.clean(), "INV-006", sample=sample / 100
    )
    assert case is None
