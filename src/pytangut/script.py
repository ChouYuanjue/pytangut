"""Unicode Tangut script inspection and normalization helpers."""

from __future__ import annotations

import re
import unicodedata as ud

TANGUT_IDEOGRAPH_RANGES = (
    (0x17000, 0x187FF),  # Tangut
    (0x18D00, 0x18D7F),  # Tangut Supplement
)

TANGUT_COMPONENT_RANGES = (
    (0x18800, 0x18AFF),  # Tangut Components
    (0x18D80, 0x18DFF),  # Tangut Components Supplement
)

_TANGUT_RUN_RE = re.compile(r"[\U00017000-\U000187FF\U00018D00-\U00018D7F]+")
_TONE_TRANS = str.maketrans("¹²", "12")


def is_tangut_ideograph(ch: str) -> bool:
    """Return True if ``ch`` is a single Tangut ideograph character."""
    if len(ch) != 1:
        return False
    cp = ord(ch)
    return any(lo <= cp <= hi for lo, hi in TANGUT_IDEOGRAPH_RANGES)


def is_tangut_component(ch: str) -> bool:
    """Return True if ``ch`` is a single Tangut component character."""
    if len(ch) != 1:
        return False
    cp = ord(ch)
    return any(lo <= cp <= hi for lo, hi in TANGUT_COMPONENT_RANGES)


def is_tangut(ch: str) -> bool:
    """Return True if ``ch`` is any Tangut ideograph or component character."""
    return is_tangut_ideograph(ch) or is_tangut_component(ch)


def has_tangut(text: str) -> bool:
    """Return True if ``text`` contains at least one Tangut ideograph."""
    return any(is_tangut_ideograph(c) for c in text)


def extract_tangut_runs(text: str) -> list[str]:
    """Extract contiguous runs of Tangut ideographs from ``text``."""
    return _TANGUT_RUN_RE.findall(text)


def codepoints(text: str) -> list[str]:
    """Return formatted ``U+XXXXX`` Unicode code points for each character."""
    return [f"U+{ord(ch):04X}" for ch in text]


def from_codepoint(code: str) -> str:
    """Parse a ``U+XXXXX`` string and return the corresponding Tangut ideograph."""
    cleaned = code.strip().upper().removeprefix("U+")
    try:
        cp = int(cleaned, 16)
    except ValueError as exc:
        raise ValueError(f"Invalid Unicode code point: {code!r}") from exc
    if not (0 <= cp <= 0x10FFFF):
        raise ValueError(f"Code point out of range: {code!r}")
    ch = chr(cp)
    if not is_tangut_ideograph(ch):
        raise ValueError(f"Expected a Tangut ideograph code point, got {code!r}")
    return ch


def normalize_key(text: str) -> str:
    """NFC-normalize, casefold, and collapse whitespace."""
    return " ".join(ud.normalize("NFC", text.casefold()).split())


def normalize_sound(text: str) -> str:
    """Normalize phonetic reconstruction strings for exact-surface lookup.

    Converts superscript tone digits ``¹²`` to ``12`` and removes spacing/dot delimiters.
    Never merges distinct scholarly reconstruction systems.
    """
    return re.sub(r"[\s.·\-]", "", normalize_key(text).translate(_TONE_TRANS))
