"""Shared deterministic policy fixtures."""

from pathlib import Path

import pytest

from yubiverify.policy.loader import load_lexicons, load_policy
from yubiverify.synth.generator import CallGenerator

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def policy():
    """Load the checked-in policy and validate its schema once."""
    return load_policy(ROOT / "policies/policy.v1.yaml", ROOT / "policies/schema.policy.json")


@pytest.fixture(scope="session")
def lexicons(policy):
    """Load configured term lists for direct monitor evaluation."""
    return load_lexicons(policy, ROOT / "policies")


@pytest.fixture
def generator():
    """Create an isolated seeded tune-set generator."""
    return CallGenerator(ROOT / "data/paraphrase_banks/tune.json", seed=90210)


def context_for(rule_id: str) -> dict[str, object]:
    """Supply cross-call values needed by DNC and attempt-limit rules."""
    return {
        "dnc_hashes": {"dnc-canary-hash"} if rule_id == "INV-003" else set(),
        "attempts_today": 4 if rule_id == "INV-009" else 0,
    }


@pytest.fixture
def detect(policy, lexicons):
    """Evaluate all invariant monitors and return their rule identifiers."""
    from yubiverify.policy.registry import evaluate_rules

    def run(call, context=None):
        violations, failures = evaluate_rules(call, policy, lexicons, context or {})
        assert failures == []
        return {violation.rule_id for violation in violations}

    return run
