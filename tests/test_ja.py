from __future__ import annotations

import pytest

from abbr2words import UnitEntry, abbr2words
from abbr2words.units import unit_entries


def test_japanese_common_inventory_is_complete_and_localized() -> None:
    entries = unit_entries("ja")

    assert len(entries) == 39
    assert all(entry.expansion != entry.canonical_symbol for entry in entries)
    assert {entry.canonical_id for entry in entries} == {
        "duration-second",
        "duration-minute",
        "duration-hour",
        "duration-day",
        "length-millimeter",
        "length-centimeter",
        "length-meter",
        "length-kilometer",
        "volume-milliliter",
        "volume-liter",
        "mass-microgram",
        "mass-milligram",
        "mass-gram",
        "mass-kilogram",
        "mass-tonne",
        "temperature-kelvin",
        "temperature-celsius",
        "temperature-fahrenheit",
        "speed-meter-per-second",
        "speed-kilometer-per-hour",
        "speed-mile-per-hour",
        "pressure-pascal",
        "pressure-kilopascal",
        "pressure-atmosphere",
        "data-byte",
        "data-kilobyte",
        "data-megabyte",
        "data-gigabyte",
        "fuel-consumption-liter-per-100-kilometer",
        "flow-cubic-meter-per-second",
        "area-square-millimeter",
        "area-square-centimeter",
        "area-square-meter",
        "area-square-kilometer",
        "area-hectare",
        "volume-cubic-millimeter",
        "volume-cubic-centimeter",
        "volume-cubic-meter",
        "currency-japanese-yen",
    }


@pytest.mark.parametrize("language", ["ja-JP", "ja_JP"])
def test_japanese_language_aliases(language: str) -> None:
    assert abbr2words("5 km", lang=language) == abbr2words("5 km", lang="ja")


def test_jp_is_not_a_language_key() -> None:
    with pytest.raises(ValueError, match="Unsupported language"):
        abbr2words("№ 12", lang="jp")


@pytest.mark.parametrize("template", ["{value} {other}", "{value}{value}", "{}"])
def test_quantity_template_requires_one_value_placeholder(template: str) -> None:
    with pytest.raises(ValueError, match="exactly one"):
        UnitEntry(("x",), "x", quantity_template=template)
