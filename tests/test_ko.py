from __future__ import annotations

import pytest

from abbr2words import abbr2words
from abbr2words.units import unit_entries


def test_korean_common_inventory_is_complete_and_localized() -> None:
    entries = unit_entries("ko")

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
        "currency-south-korean-won",
    }


@pytest.mark.parametrize("language", ["ko-KR", "ko_KR"])
def test_korean_language_aliases(language: str) -> None:
    assert abbr2words("5 km", lang=language) == abbr2words("5 km", lang="ko")
