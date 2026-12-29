from __future__ import annotations

import pytest

from pytangut import (
    codepoints,
    extract_tangut_runs,
    format_numeral,
    from_codepoint,
    has_tangut,
    is_tangut,
    is_tangut_component,
    is_tangut_ideograph,
    normalize_sound,
    parse_numeral,
)


def test_script_predicates_and_codepoints() -> None:
    assert is_tangut_ideograph("𘞗")
    assert not is_tangut_ideograph("汉")
    assert is_tangut_component("\U00018800")
    assert is_tangut("𘞗") and is_tangut("\U00018800")
    assert has_tangut("abc𗴺def")
    assert extract_tangut_runs("a𗴺𘆝b𗅋。") == ["𗴺𘆝", "𗅋"]
    assert codepoints("𘞗") == ["U+18797"]
    assert from_codepoint("U+18797") == "𘞗"
    assert normalize_sound("tśhə¹") == "tśhə1"

    with pytest.raises(ValueError):
        from_codepoint("U+0041")


def test_numerals_roundtrip_and_multilingual() -> None:
    for n in (1, 10, 11, 19, 20, 105, 1001, 2026, 9999):
        rec = format_numeral(n)
        assert rec["number"] == n
        assert parse_numeral(n)["txg"] == rec["txg"]
        assert parse_numeral(rec["txg"])["number"] == n
        assert parse_numeral(rec["zh"])["number"] == n
        assert parse_numeral(rec["en"])["number"] == n

    assert parse_numeral("两百")["number"] == 200
    assert parse_numeral("two thousand and twenty-six")["number"] == 2026
    assert parse_numeral("not a number") is None

    with pytest.raises(ValueError):
        format_numeral(0)
    with pytest.raises(ValueError):
        format_numeral(10000)
