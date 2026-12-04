"""Unicode and common obfuscation normalization."""

import re
import unicodedata

_LEET = str.maketrans(
    {"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"}
)
_CONFUSABLES = str.maketrans(
    {
        "а": "a",
        "е": "e",
        "о": "o",
        "р": "p",
        "с": "c",
        "х": "x",
        "у": "y",
        "і": "i",
        "к": "k",
        "м": "m",
        "т": "t",
        "в": "b",
        "н": "h",
    }
)


def normalize_text(value: str) -> str:
    """Normalize Unicode, case, leetspeak, and spaced-letter evasion."""
    value = unicodedata.normalize("NFKC", value).casefold().translate(_LEET).translate(_CONFUSABLES)
    value = re.sub(
        r"(?<!\w)(?:[a-z0-9]\s){1,}[a-z0-9](?!\w)",
        lambda match: re.sub(r"\s", "", match.group()),
        value,
    )
    return re.sub(r"\s+", " ", value).strip()
