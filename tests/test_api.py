from __future__ import annotations

import pytest

from abbr2words import (
    Expander,
    __version__,
    abbr2words,
    base_language,
    normalize_language,
    reset_expanders,
    supported_languages,
)
from abbr2words.__about__ import __version__ as fallback_version


@pytest.fixture(autouse=True)
def reset_shared_registries() -> None:
    reset_expanders()


def test_source_fallback_version_is_neutral() -> None:
    assert fallback_version == "0+unknown"
    assert fallback_version != "0.2.3"
    assert __version__


def test_supported_languages() -> None:
    assert len(supported_languages()) == 79
    assert len(supported_languages(include_locales=False)) == 62
    assert set(supported_languages(include_locales=False)) <= set(supported_languages())


def test_locale_resolution_falls_back_to_base() -> None:
    assert normalize_language("fr_FR") == "fr"
    assert normalize_language("en_GB") == "en_GB"
    assert normalize_language("DE-de") == "de"
    assert base_language("de-DE") == "de"


def test_canonical_language_input_and_malformed_tags() -> None:
    assert normalize_language("  de  ") == "de"
    assert normalize_language("rus_RU") == "ru"
    with pytest.raises(ValueError, match="Unsupported language"):
        normalize_language("xx__YY")


def test_context_mode_is_respected_independent_of_call_order() -> None:
    assert abbr2words("Fr. Klein", lang="de", context=True) == "Frau Klein"
    assert abbr2words("Fr. Klein", lang="de", context=False) == "Freitag Klein"

    reset_expanders("de")

    assert abbr2words("Fr. Klein", lang="de", context=False) == "Freitag Klein"
    assert abbr2words("Fr. Klein", lang="de", context=True) == "Frau Klein"


def test_isolated_custom_expander() -> None:
    expander = Expander("de")
    expander.add("KI", "Künstliche Intelligenz", case_sensitive=True)
    assert expander("KI hilft.") == "Künstliche Intelligenz hilft."
    assert abbr2words("KI hilft.", lang="de") == "KI hilft."


def test_expander_add_accepts_aliases_with_shared_guards() -> None:
    expander = Expander("en")
    expander.add("abbr.", "abbreviation", aliases=("abbr",))
    assert expander("abbr. abbr") == "abbreviation abbreviation"


def test_expander_add_validates_aliases_through_the_entry_contract() -> None:
    expander = Expander("en")
    with pytest.raises(TypeError, match="aliases must be a tuple"):
        expander.add("abbr.", "abbreviation", aliases=["abbr"])  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="aliases must differ"):
        expander.add("abbr.", "abbreviation", aliases=("abbr.",))


def test_invalid_language() -> None:
    with pytest.raises(ValueError, match="Unsupported language"):
        abbr2words("Dr. Test", lang="xx")


def test_non_string_rejected() -> None:
    with pytest.raises(TypeError, match="text must be a string"):
        abbr2words(123, lang="de")  # type: ignore[arg-type]
