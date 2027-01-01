from __future__ import annotations

from abbr2words import normalize_language


def test_dutch_aliases_and_common_abbreviations() -> None:
    assert normalize_language("nld-NL") == "nl"
