from __future__ import annotations

from abbr2words.unit_data.common import COMMON_UNIT_DEFINITIONS, UNIT_LABELS
from abbr2words.units import iter_unit_matches, unit_entries


def test_all_common_vietnamese_units_have_spoken_labels() -> None:
    expected = {definition.canonical_id for definition in COMMON_UNIT_DEFINITIONS}
    assert set(UNIT_LABELS["vi"]) == expected
    assert len(unit_entries("vi")) == len(COMMON_UNIT_DEFINITIONS) + 1
    assert all(
        entry.expansion != entry.canonical_symbol
        for entry in unit_entries("vi")
        if entry.category != "currency"
    )


def test_vietnamese_currency_identity() -> None:
    for source, symbol in (("1000 VND", "VND"), ("₫1000", "₫")):
        matches = tuple(iter_unit_matches(source, "vi"))
        assert len(matches) == 1
        assert matches[0].canonical_id == "currency-vietnamese-dong"
        assert matches[0].symbol == symbol
        assert matches[0].value == "1000"
        assert matches[0].expansion == "đồng Việt Nam"
