"""Unicode and obfuscation normalization tests."""

from yubiverify.engine.text.normalize import normalize_text


def test_normalize_unicode_case_leetspeak_and_spacing():
    """Unicode width, case, leetspeak, and spaced words normalize consistently."""
    assert normalize_text("ＯＰＴ OUT") == "opt out"
    assert normalize_text("d0 n0t c@ll") == "do not call"
    assert normalize_text("o p t  o u t") == "opt out"
