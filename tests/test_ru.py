from __future__ import annotations

import pytest

from abbr2words import abbr2words, normalize_language
from abbr2words.units import iter_unit_matches


def test_russian_alias_and_flexible_horizontal_whitespace() -> None:
    assert normalize_language("rus_RU") == "ru"


@pytest.mark.parametrize(
    "text",
    [
        "5 л/100 км",
        "5 л/100\u00a0км",
        "5 л/100\u202fкм",
        "5 мм рт. ст.",
        "5 мм\u00a0рт.\u00a0ст.",
        "5 мм\u202fрт.\u202fст.",
    ],
)
def test_russian_compound_unit_symbols_accept_horizontal_whitespace(text: str) -> None:
    assert abbr2words(text, lang="ru") != text


@pytest.mark.parametrize(
    ("latin_text", "russian_text", "canonical_id"),
    [
        ("5 kg", "5 кг", "mass-kilogram"),
        ("60 Hz", "60 Гц", "frequency-hertz"),
        ("100 W", "100 Вт", "power-watt"),
        ("220 V", "220 В", "voltage-volt"),
        ("101 kPa", "101 кПа", "pressure-kilopascal"),
    ],
)
def test_russian_symbol_aliases_share_canonical_unit_identity(
    latin_text: str, russian_text: str, canonical_id: str
) -> None:
    latin = list(iter_unit_matches(latin_text, "ru"))
    russian = list(iter_unit_matches(russian_text, "ru"))

    assert len(latin) == 1
    assert len(russian) == 1
    assert latin[0].canonical_id == russian[0].canonical_id == canonical_id
    assert latin[0].expansion == russian[0].expansion
