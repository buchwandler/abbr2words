from __future__ import annotations

import pytest

from abbr2words import abbr2words, abbr2words_with_replacements, get_expander


def test_initialism_fallback_preserves_sentence_punctuation_and_source_offsets() -> None:
    source = "He signed J.H."
    result = get_expander("en").expand_with_replacements(source)
    assert result.text == "He signed J H."
    assert [(item.start, item.end, item.text, item.priority) for item in result.replacements] == [
        (10, 14, "J H.", 50)
    ]


def test_registered_entries_outrank_generic_initialism_fallback() -> None:
    result = get_expander("en").expand_with_replacements("e.g. E.G. U.S. M.S.")
    assert result.text == "for example E G U S M S."
    assert [item.source for item in result.replacements] == [
        "abbr:e.g.",
        "abbr:initialism",
        "abbr:U.S.",
        "abbr:M.S.",
    ]
    assert result.replacements[0].priority > result.replacements[1].priority


def test_english_id_replacements_preserve_source_spans_and_provenance() -> None:
    source = "ID IDs' ID’s."
    result = abbr2words_with_replacements(source, lang="en-us")

    assert result.text == "I D I Ds' I D’s."
    assert [
        (item.start, item.end, source[item.start : item.end], item.text, item.source)
        for item in result.replacements
    ] == [
        (0, 2, "ID", "I D", "abbr:I.D."),
        (3, 6, "IDs", "I Ds", "abbr:IDs"),
        (8, 10, "ID", "I D", "abbr:I.D."),
    ]


@pytest.mark.parametrize("mode", ["dotted_only", "spell_undotted", "conservative_undotted"])
def test_english_id_respects_protected_spans(mode: str) -> None:
    source = "ID and ID"
    assert abbr2words(source, lang="en", initialism_mode=mode, protected_spans=[(0, 2)]) == (
        "ID and I D"
    )
