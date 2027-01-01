from __future__ import annotations

from abbr2words import abbr2words_with_replacements


def test_reviewed_and_generic_provenance_are_distinct() -> None:
    result = abbr2words_with_replacements(
        "BBC TST E.G.", lang="en", initialism_mode="spell_undotted"
    )
    assert result.text == "B B C T S T E G."
    assert [(item.source, item.rule) for item in result.replacements] == [
        ("abbr:BBC", "abbr:BBC"),
        ("abbr:initialism-undotted", "abbr:initialism-undotted"),
        ("abbr:initialism", "abbr:initialism"),
    ]
