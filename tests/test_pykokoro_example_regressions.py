from __future__ import annotations

from abbr2words import abbr2words
from examples.abbreviations import TEXT as ENGLISH_TEXT
from examples.german import TEXT as GERMAN_TEXT


def test_supplied_english_text_regressions() -> None:
    output = abbr2words(ENGLISH_TEXT, lang="en-us")
    assert "Mister Schmidt" in output
    assert "Doctor Brown" in output
    assert "Saint Patrick's Cathedral" in output
    assert "123 Main Street" in output
    assert "District of Columbia" in output
    assert "U S A" in output
    assert "I D card" in output
    assert "as soon as possible" in output
    assert "15 year" in output
    assert "Massachusetts Institute of Technology" in output
    assert "chief executive officer" in output
    assert "questions and answers" in output
    assert "postscript" in output
    assert "P.South" not in output
    assert "37°circa" not in output
    assert "37 degree Celsius." in output


def test_supplied_german_text_remains_abbreviation_only() -> None:
    output = abbr2words(GERMAN_TEXT, lang="de")
    assert "Professor Klein" in output
    assert "gegebenenfalls" in output
    assert "zirka" in output
    assert "zuzüglich" in output
    assert "14.05.2026" in output
    assert "18:20" in output


def test_supplied_english_text_regresses_id_forms() -> None:
    output = abbr2words(ENGLISH_TEXT, lang="en-us")
    assert "The I D and I Ds' records use the I D's title and I Ds’ labels." in output
