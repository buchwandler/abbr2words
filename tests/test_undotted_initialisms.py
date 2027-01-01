from __future__ import annotations

import pytest

from abbr2words import (
    Expander,
    abbr2words,
    abbr2words_with_replacements,
    get_shared_expander,
)


def test_protected_spans_skip_the_generic_fallback() -> None:
    source = "BBC News"
    assert (
        abbr2words(
            source,
            lang="en",
            initialism_mode="spell_undotted",
            protected_spans=[(0, 3)],
        )
        == source
    )


def test_replacement_offsets_and_provenance_are_source_aligned() -> None:
    source = "See BBC, PDF."
    result = abbr2words_with_replacements(
        source,
        lang="en",
        initialism_mode="spell_undotted",
        initialism_case="lower",
        registered_initialism_mode="spell",
    )
    assert result.text == "See b b c, p d f."
    assert [
        (item.start, item.end, source[item.start : item.end], item.text, item.source, item.entry_id)
        for item in result.replacements
    ] == [
        (4, 7, "BBC", "b b c", "abbr:BBC", "abbr:BBC"),
        (9, 12, "PDF", "p d f", "abbr:PDF", "abbr:PDF"),
    ]


def test_shared_cache_includes_initialism_policy() -> None:
    default = get_shared_expander("en")
    undotted = get_shared_expander("en", initialism_mode="spell_undotted")
    lower = get_shared_expander("en", initialism_mode="spell_undotted", initialism_case="lower")
    assert default is not undotted
    assert undotted is not lower
    assert default.initialism_policy.mode == "dotted_only"
    assert undotted.initialism_policy.mode == "spell_undotted"
    assert lower.initialism_policy.case == "lower"


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"initialism_mode": "invalid"}, "initialism_mode"),
        ({"initialism_case": "invalid"}, "initialism_case"),
        ({"registered_initialism_mode": "invalid"}, "registered_initialism_mode"),
    ],
)
def test_invalid_policies_are_rejected(kwargs: dict[str, str], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        Expander("en", **kwargs)  # type: ignore[arg-type]
