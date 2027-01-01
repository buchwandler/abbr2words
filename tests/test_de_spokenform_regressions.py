from __future__ import annotations

from abbr2words import abbr2words_with_replacements


def test_ip_address_is_an_exact_entry_not_a_boundary_relaxation() -> None:
    source = "Die IP-Adresse ist bekannt."
    result = abbr2words_with_replacements(source, lang="de")

    assert result.text == "Die I P Adresse ist bekannt."
    assert len(result.replacements) == 1

    replacement = result.replacements[0]
    assert source[replacement.start : replacement.end] == "IP-Adresse"
    assert replacement.replacement == "I P Adresse"
    assert replacement.rule == "abbr:IP-Adresse"
