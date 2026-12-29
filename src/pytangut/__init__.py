"""pytangut: A pure-Python computational linguistics and philology toolkit for Tangut.

All string offsets returned by the API are Unicode code-point indices, end-exclusive.
"""

from __future__ import annotations

from .corpus import TangutCorpus
from .edition import iter_lines, run_batch, write_reading_sheet
from .lexicon import Reader, TangutReader
from .numerals import format_numeral, parse_numeral, spell_english
from .phonology import SUPPORTED_SYSTEMS, analyze_phonology
from .script import (
    codepoints,
    extract_tangut_runs,
    from_codepoint,
    has_tangut,
    is_tangut,
    is_tangut_component,
    is_tangut_ideograph,
    normalize_key,
    normalize_sound,
)

__version__ = "0.1.0"

# Concise alias
phonology = analyze_phonology

__all__ = [
    "SUPPORTED_SYSTEMS",
    "Reader",
    "TangutCorpus",
    "TangutReader",
    "__version__",
    "analyze_phonology",
    "codepoints",
    "extract_tangut_runs",
    "format_numeral",
    "from_codepoint",
    "has_tangut",
    "is_tangut",
    "is_tangut_component",
    "is_tangut_ideograph",
    "iter_lines",
    "normalize_key",
    "normalize_sound",
    "parse_numeral",
    "phonology",
    "run_batch",
    "spell_english",
    "write_reading_sheet",
]
