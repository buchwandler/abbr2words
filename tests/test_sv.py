from __future__ import annotations

from abbr2words import normalize_language


def test_swedish_alias_and_prose_abbreviations() -> None:
    assert normalize_language("swe-SE") == "sv"
