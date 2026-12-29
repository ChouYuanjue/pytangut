"""Tangut cardinal numeral parsing and rendering (1–9,999).

Code points follow Unicode UAX #60 (kTGT_Numeric) and L2/25-055 composition rules.
"""

from __future__ import annotations

import re
from typing import Any

NUMERAL_REFERENCE = "https://www.unicode.org/L2/L2025/25055-ktangutnumeric.pdf"

_UNITS = (0, 0x17C17, 0x1829D, 0x1785E)  # 1, 10, 100, 1000
_DIGITS = (
    0,
    0x18229,  # 1
    0x1736B,  # 2
    0x18555,  # 3
    0x17943,  # 4
    0x173C1,  # 5
    0x17901,  # 6
    0x174B9,  # 7
    0x1824B,  # 8
    0x178AD,  # 9
)
_CN_DIGITS = "零一二三四五六七八九"
_CN_UNITS = ("", "十", "百", "千")

_EN_SMALL = (
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
    "thirteen",
    "fourteen",
    "fifteen",
    "sixteen",
    "seventeen",
    "eighteen",
    "nineteen",
)
_EN_TENS = (
    "",
    "",
    "twenty",
    "thirty",
    "forty",
    "fifty",
    "sixty",
    "seventy",
    "eighty",
    "ninety",
)


def spell_english(n: int) -> str:
    """Spell an integer 0 <= n <= 9999 in English words."""
    if not 0 <= n <= 9999:
        raise ValueError("Integer must be between 0 and 9999")
    if n < 20:
        return _EN_SMALL[n]
    if n < 100:
        rem = n % 10
        return _EN_TENS[n // 10] + (f" {_EN_SMALL[rem]}" if rem else "")
    if n < 1000:
        rem = n % 100
        return f"{_EN_SMALL[n // 100]} hundred" + (f" {spell_english(rem)}" if rem else "")
    rem = n % 1000
    return f"{_EN_SMALL[n // 1000]} thousand" + (f" {spell_english(rem)}" if rem else "")


def format_numeral(n: int) -> dict[str, Any]:
    """Render an integer ``1 <= n <= 9999`` in Tangut, Chinese, and English."""
    if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= 9999:
        raise ValueError("Tangut cardinal numerals require an integer in 1..9999")
    places: list[int] = []
    zh = ""
    txg = ""
    gap = False
    for pos in (3, 2, 1, 0):
        d = (n // (10**pos)) % 10
        if not d:
            if zh:
                gap = True
            continue
        if gap:
            zh += "零"
        gap = False
        omit_zh = pos == 1 and d == 1 and not zh
        if not omit_zh:
            zh += _CN_DIGITS[d]
        zh += _CN_UNITS[pos]
        if pos == 0 or d != 1:
            txg += chr(_DIGITS[d])
        if pos:
            txg += chr(_UNITS[pos])
        places.append(d * (10**pos))
    return {
        "number": n,
        "txg": txg,
        "zh": zh,
        "en": spell_english(n),
        "places": places,
        "source": NUMERAL_REFERENCE,
    }


_BY_TXG: dict[str, int] = {}
_BY_ZH: dict[str, int] = {}
_BY_EN: dict[str, int] = {}

for _i in range(1, 10000):
    _rec = format_numeral(_i)
    _BY_TXG[_rec["txg"]] = _i
    _BY_ZH[_rec["zh"]] = _i
    _BY_EN[_rec["en"]] = _i


def parse_numeral(value: int | str) -> dict[str, Any] | None:
    """Parse a Tangut, Chinese, English, or Arabic cardinal numeral in 1..9999.

    Returns ``None`` if the input is not a recognized cardinal numeral.
    """
    if isinstance(value, int) and not isinstance(value, bool):
        return format_numeral(value) if 1 <= value <= 9999 else None
    text = re.sub(r"[。？！!?.,]+$", "", str(value).strip())
    if not text:
        return None
    if re.fullmatch(r"[1-9][0-9]{0,3}", text):
        return format_numeral(int(text))
    if text in _BY_TXG:
        return format_numeral(_BY_TXG[text])
    zh_norm = text.replace("两", "二").replace("兩", "二")
    if zh_norm in _BY_ZH:
        return format_numeral(_BY_ZH[zh_norm])
    en_norm = " ".join(re.sub(r"[-,]", " ", text.lower()).split())
    en_norm = re.sub(r"\band\b", " ", en_norm)
    en_norm = " ".join(en_norm.split())
    if en_norm in _BY_EN:
        return format_numeral(_BY_EN[en_norm])
    return None
