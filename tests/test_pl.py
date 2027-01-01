from __future__ import annotations

from abbr2words import normalize_language


def test_polish_alias_and_guarded_references() -> None:
    assert normalize_language("pol-PL") == "pl"
