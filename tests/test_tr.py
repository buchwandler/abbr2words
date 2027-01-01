from __future__ import annotations

from abbr2words import normalize_language


def test_turkish_alias_and_case_sensitive_entries() -> None:
    assert normalize_language("tur_TR") == "tr"
