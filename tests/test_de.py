from __future__ import annotations

import pytest

from abbr2words import (
    abbr2words,
    abbr2words_with_replacements,
    get_shared_expander,
    reset_expanders,
)


@pytest.fixture(autouse=True)
def reset_shared_registries() -> None:
    reset_expanders()


def test_minimum_and_minute_are_distinct_case_sensitive_entries() -> None:
    expander = get_shared_expander("de")
    minimum = expander.get_abbreviation("min.", case_sensitive=True)
    minute = expander.get_abbreviation("Min.", case_sensitive=True)

    assert minimum is not None
    assert minimum.expansion == "minimal"
    assert minimum.case_sensitive is True
    assert minute is not None
    assert minute.expansion == "Minute"
    assert minute.case_sensitive is True


def test_german_reviewed_ordinary_abbreviations_are_registered_once() -> None:
    expander = get_shared_expander("de")
    gem = expander.get_abbreviation("gem.")
    abt = expander.get_abbreviation("Abt.")
    absatz = expander.get_abbreviation("Abs.")

    assert gem is not None
    assert gem.expansion == "gemäß"
    assert abt is not None
    assert abt.expansion == "Abteilung"
    assert absatz is not None
    assert sum(entry.abbreviation == "gem." for entry in expander.entries.values()) == 1
    assert sum(entry.abbreviation == "Abt." for entry in expander.entries.values()) == 1


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Siehe vgl.", "Siehe vergleiche."),
        ("Das gilt i.d.R.", "Das gilt in der Regel."),
        ("Geräte o.ä.", "Geräte oder ähnliches."),
        ("Das geschieht u.U.", "Das geschieht unter Umständen."),
    ],
)
def test_german_missing_abbreviations_preserve_sentence_final_period(
    source: str, expected: str
) -> None:
    result = abbr2words(source, lang="de")
    assert result == expected
    assert result.count(".") == 1


def test_german_missing_abbreviations_are_atomic_and_registered_once() -> None:
    source = "i.d.R. gilt das"
    result = abbr2words_with_replacements(source, lang="de")
    assert result.text == "in der Regel gilt das"
    assert len(result.replacements) == 1
    item = result.replacements[0]
    assert (item.start, item.end, item.matched_text) == (0, 6, "i.d.R.")
    assert item.text == "in der Regel"
    assert item.source == "abbr:i.d.R."
    assert item.rule_id == "abbr:i.d.R."

    expander = get_shared_expander("de")
    for abbreviation, expansion in {
        "vgl.": "vergleiche",
        "i.d.R.": "in der Regel",
        "o.ä.": "oder ähnliches",
        "u.U.": "unter Umständen",
    }.items():
        entry = expander.get_abbreviation(abbreviation)
        assert entry is not None
        assert entry.expansion == expansion
        assert (
            sum(candidate.abbreviation == abbreviation for candidate in expander.entries.values())
            == 1
        )


@pytest.mark.parametrize(
    ("source", "abbreviation", "expansion"),
    [
        ("vgl. Abschnitt", "vgl.", "vergleiche"),
        ("i.d.R. gilt", "i.d.R.", "in der Regel"),
        ("o.ä. Geräte", "o.ä.", "oder ähnliches"),
        ("u.U. später", "u.U.", "unter Umständen"),
    ],
)
def test_german_abbreviations_keep_source_aligned_replacement_metadata(
    source: str, abbreviation: str, expansion: str
) -> None:
    result = abbr2words_with_replacements(source, lang="de")
    assert result.text == source.replace(abbreviation, expansion)
    assert len(result.replacements) == 1
    item = result.replacements[0]
    start = source.index(abbreviation)
    assert (item.start, item.end) == (start, start + len(abbreviation))
    assert item.matched_text == abbreviation
    assert item.text == expansion
    assert item.source == f"abbr:{abbreviation}"
    assert item.rule_id == f"abbr:{abbreviation}"
    assert item.language == "de"
