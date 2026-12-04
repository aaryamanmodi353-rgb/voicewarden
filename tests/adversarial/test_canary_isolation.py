"""Canary label secrecy proof."""

import json

from yubiverify.canary.injector import CanaryInjector


def test_canary_marker_never_enters_detector_visible_call(generator):
    """The HMAC ground-truth marker is absent from serialized event fields."""
    clean = generator.clean()
    case = CanaryInjector(rate=1.0, secret=b"test-secret").create(clean, "INV-006", sample=0.0)
    encoded = json.dumps(case.call.model_dump(mode="json"), sort_keys=True)
    assert case.marker not in encoded
    assert case.expected_rule not in encoded
