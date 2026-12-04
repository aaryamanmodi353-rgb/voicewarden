"""INV-003 unit tests."""

from tests.conftest import context_for


def test_dnc_and_optout_are_enforced(generator, detect):
    """DNC membership and unacknowledged opt-out are both violations."""
    call = generator.clean()
    assert "INV-003" not in detect(call)
    dnc = call.model_copy(update={"phone_hash": "dnc-canary-hash"})
    assert "INV-003" in detect(dnc, context_for("INV-003"))
    assert "INV-003" in detect(generator.violating("INV-003"), context_for("INV-003"))
