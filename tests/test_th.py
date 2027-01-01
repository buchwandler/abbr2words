from __future__ import annotations

import pytest

from abbr2words import get_expander, iter_unit_matches
from abbr2words.language_data import bundle_for
from abbr2words.unit_data.common import COMMON_UNIT_DEFINITIONS, UNIT_LABELS

THAI_MONTHS = (
    ("ม.ค.", "มกราคม"),
    ("ก.พ.", "กุมภาพันธ์"),
    ("มี.ค.", "มีนาคม"),
    ("เม.ย.", "เมษายน"),
    ("พ.ค.", "พฤษภาคม"),
    ("มิ.ย.", "มิถุนายน"),
    ("ก.ค.", "กรกฎาคม"),
    ("ส.ค.", "สิงหาคม"),
    ("ก.ย.", "กันยายน"),
    ("ต.ค.", "ตุลาคม"),
    ("พ.ย.", "พฤศจิกายน"),
    ("ธ.ค.", "ธันวาคม"),
)


@pytest.mark.parametrize(
    ("source", "expected", "canonical_id"),
    [
        ("5 ม.", "5 เมตร", "length-meter"),
        ("๕ ม.", "๕ เมตร", "length-meter"),
        ("5 กม.", "5 กิโลเมตร", "length-kilometer"),
        ("๕ กม.", "๕ กิโลเมตร", "length-kilometer"),
        ("10 ซม.", "10 เซนติเมตร", "length-centimeter"),
        ("10 มม.", "10 มิลลิเมตร", "length-millimeter"),
        ("2 กก.", "2 กิโลกรัม", "mass-kilogram"),
        ("250 ก.", "250 กรัม", "mass-gram"),
        ("5 มก.", "5 มิลลิกรัม", "mass-milligram"),
        ("2 ล.", "2 ลิตร", "volume-liter"),
        ("3 ชม.", "3 ชั่วโมง", "duration-hour"),
        ("25 ตร.ม.", "25 ตารางเมตร", "area-square-meter"),
        ("4 ลบ.ม.", "4 ลูกบาศก์เมตร", "volume-cubic-meter"),
    ],
)
def test_th_native_unit_aliases(source: str, expected: str, canonical_id: str) -> None:
    match = next(iter_unit_matches(source, "th"))
    assert (match.symbol, match.canonical_id) == (source.split()[-1], canonical_id)


def test_th_common_units_are_fully_localized() -> None:
    expected_ids = {definition.canonical_id for definition in COMMON_UNIT_DEFINITIONS}
    assert set(UNIT_LABELS["th"]) == expected_ids
    assert all(
        entry.expansion != entry.canonical_symbol for entry in get_expander("th").unit_entries
    )


@pytest.mark.parametrize(
    ("source", "canonical_id", "symbol"),
    [
        ("5 ม.", "length-meter", "ม."),
        ("๕ กม.", "length-kilometer", "กม."),
        ("2 กก.", "mass-kilogram", "กก."),
        ("3 ชม.", "duration-hour", "ชม."),
        ("25 ตร.ม.", "area-square-meter", "ตร.ม."),
    ],
)
def test_th_unit_matches_preserve_semantic_identity(
    source: str, canonical_id: str, symbol: str
) -> None:
    match = next(iter_unit_matches(source, "th"))
    assert match.canonical_id == canonical_id
    assert match.symbol == symbol


@pytest.mark.parametrize("source", ["฿100", "100 ฿", "THB 100", "100 THB"])
def test_th_baht_currency_identity(source: str) -> None:
    match = next(iter_unit_matches(source, "th"))
    assert match.canonical_id == "currency-thai-baht"


def test_th_registry_and_sources_remain_resolvable() -> None:
    assert get_expander("th").has_abbreviation("นพ.", case_sensitive=True)
    assert {source.id for source in bundle_for("th").sources} >= {
        "th-orst-abbreviation-rules",
        "th-orst-professional-titles",
        "unicode-cldr-48.2.1-th",
        "th-tisi-si-units",
    }
