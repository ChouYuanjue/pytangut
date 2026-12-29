"""Phonological orthography analysis and optional TgtOrtho adapter."""

from __future__ import annotations

from typing import Any

SUPPORTED_SYSTEMS = ("GX202411", "GX202404", "GHC")


def analyze_phonology(text: str, system: str = "GX202411") -> dict[str, Any]:
    """Parse a Tangut phonological syllable using an explicitly chosen orthography.

    Requires the optional ``tgtortho`` package (from ``semakosa/tangut-tools``).
    Supported systems: ``GX202411`` (with IPA conversion), ``GX202404``, and ``GHC``
    (with Gong Hwang-cherng machine orthography).
    """
    if system not in SUPPORTED_SYSTEMS:
        allowed = ", ".join(SUPPORTED_SYSTEMS)
        raise ValueError(f"Unsupported system {system!r}; choose from {allowed}")
    try:
        from tgtortho import models
    except ImportError as exc:
        raise RuntimeError(
            "Optional dependency 'tgtortho' is not installed. "
            "See README.md for installing the TgtOrtho adapter."
        ) from exc

    mapping = {
        "GX202411": (models.GX202411Orthography, models.GX202411IPA, "IPA"),
        "GX202404": (models.GX202404Orthography, None, None),
        "GHC": (models.GhcOrthography, models.GhcMachineOrthography, "machine"),
    }
    cls, alt_cls, alt_name = mapping[system]
    parsed = cls(text)
    return {
        "system": system,
        "source": text,
        "canonical": str(parsed),
        "features": dict(parsed.items()),
        "alternate": str(alt_cls(parsed)) if alt_cls else None,
        "alternate_system": alt_name,
    }
