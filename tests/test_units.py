from __future__ import annotations

import pytest

from abbr2words import abbr2words, supported_languages
from abbr2words.language_data import bundle_for
from abbr2words.units import (
    NumericFormatProfile,
    iter_unit_matches,
    numeric_format_profile,
    unit_entries,
    unit_symbols,
)

CURRENT_UNIT_SPELLINGS = {
    "cs": {"hod.", "min.", "sek.", "km", "m", "cm", "mm", "kg", "g", "l"},
    "de": {"Std.", "Min.", "Sek."},
    "en": {
        "yrs.",
        "in.",
        "ft.",
        "yd.",
        "mi.",
        "mm",
        "cm",
        "km",
        "oz.",
        "lb.",
        "lbs.",
        "mg",
        "kg",
        "gal.",
        "qt.",
        "pt.",
        "tsp.",
        "tbsp.",
        "hr.",
        "hrs.",
        "sec.",
    },
    "es": {
        "h",
        "min",
        "min.",
        "seg",
        "seg.",
        "km",
        "m",
        "cm",
        "mm",
        "kg",
        "g",
        "mg",
        "l",
        "ml",
        "€",
        "EUR",
        "$",
        "USD",
        "£",
        "GBP",
    },
    "fr": {
        "h",
        "min",
        "min.",
        "sec",
        "sec.",
        "km",
        "m",
        "cm",
        "mm",
        "kg",
        "g",
        "mg",
        "l",
        "ml",
        "€",
        "EUR",
        "$",
        "USD",
        "£",
        "GBP",
    },
    "it": {
        "h",
        "min",
        "min.",
        "sec",
        "sec.",
        "km",
        "m",
        "cm",
        "mm",
        "kg",
        "g",
        "mg",
        "l",
        "ml",
        "€",
        "EUR",
        "$",
        "USD",
        "£",
        "GBP",
    },
    "pt": {
        "h",
        "min",
        "min.",
        "seg",
        "seg.",
        "km",
        "m",
        "cm",
        "mm",
        "kg",
        "g",
        "mg",
        "l",
        "ml",
        "€",
        "EUR",
        "$",
        "USD",
        "£",
        "GBP",
        "R$",
        "BRL",
    },
}


@pytest.mark.parametrize(
    "language",
    tuple(
        language
        for language in supported_languages()
        if bundle_for(language).coverage != "foundation"
    ),
)
def test_basic_metric_quantities_expand(language: str) -> None:
    symbol = "kg" if language == "de" else "g"
    assert abbr2words(f"500 {symbol}", lang=language) != f"500 {symbol}"


@pytest.mark.parametrize("source", ("500 g", "500g", "1.5 kg", "1,5 kg", "-20 °C", "−20 °C"))
def test_numeric_forms_expand(source: str) -> None:
    assert abbr2words(source, lang="en") != source


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("12 in long", "12 inch long"),
        ("a 12 in pipe", "a 12 inch pipe"),
        ("911 in an emergency", "911 in an emergency"),
        ("3 in the box", "3 in the box"),
    ],
)
def test_english_in_unit_and_preposition_collision(source: str, expected: str) -> None:
    assert abbr2words(source, lang="en") == expected


@pytest.mark.parametrize(
    "source",
    ["1992 in Clareen", "1977 in Istanbul", "2002 in London", "10 in 2002"],
)
def test_english_year_like_values_do_not_claim_lexical_in_as_inches(source: str) -> None:
    assert tuple(iter_unit_matches(source, "en")) == ()
    assert abbr2words(source, lang="en") == source


@pytest.mark.parametrize("source", ["999 in Clareen", "2100 in Clareen", "12 in long"])
def test_english_non_year_like_in_measurements_remain_supported(source: str) -> None:
    assert len(tuple(iter_unit_matches(source, "en"))) == 1


@pytest.mark.parametrize(
    ("source", "expected"),
    (
        ("30,000.10 in.", "30,000.10 inch"),
        ("30,000.10 ft.", "30,000.10 foot"),
        ("30,000.10 kg", "30,000.10 kilogram"),
    ),
)
def test_english_grouped_decimal_units_expand_lexically(source: str, expected: str) -> None:
    assert abbr2words(source, lang="en") == expected


@pytest.mark.parametrize("space", (" ", "\u00a0", "\u202f", ""))
def test_grouped_numbers_and_compact_units(space: str) -> None:
    source = f"1{space}000{space}kg"
    assert "kilogram" in abbr2words(source, lang="en")


@pytest.mark.parametrize(
    "source",
    ("1,23,456 g", "1.234,56 kg", "1\u00a0234 g", "١٬٢٣٤٫٥٦ g"),
)
def test_numeric_profiles_preserve_locale_written_values(source: str) -> None:
    matches = tuple(iter_unit_matches(source, "de"))

    assert len(matches) == 1
    assert matches[0].value == source.rsplit(" ", 1)[0]


def test_numeric_profiles_are_explicit_and_malformed_grouping_fails_closed() -> None:
    profile = numeric_format_profile("de")
    assert isinstance(profile, NumericFormatProfile)
    assert profile.grouping == "flexible"
    assert tuple(iter_unit_matches("1,234,56 kg", "de")) == ()
    assert tuple(iter_unit_matches("1.234.56 kg", "de")) == ()


@pytest.mark.parametrize("source", ("m", "g", "h", "s", "C", "F", "B", "T", "section g", "m/s"))
def test_standalone_symbols_and_partial_compounds_are_unchanged(source: str) -> None:
    assert abbr2words(source, lang="en") == source


@pytest.mark.parametrize(
    ("source", "expected"),
    (
        ("500 g,", "500 gram,"),
        ("500 g.", "500 gram."),
        ("5 km/h", "5 kilometer per hour"),
        ("20 m²", "20 square meter"),
        ("20 °C", "20 degree Celsius"),
    ),
)
def test_complete_units_preserve_suffix_and_expand_as_one_expression(
    source: str, expected: str
) -> None:
    assert abbr2words(source, lang="en") == expected


@pytest.mark.parametrize("language", supported_languages())
def test_every_reviewed_unit_requires_numeric_context(language: str) -> None:
    for entry in unit_entries(language):
        assert entry.requires_numeric_value
        for symbol in entry.symbols:
            if entry.allow_lexical_overlap:
                assert language.split("_", 1)[0] == "fr"
                assert symbol == "min."
                assert abbr2words(symbol, lang=language) == "minimum."
                continue
            if entry.category == "magnitude":
                expected = entry.expansion + "." if symbol.endswith(".") else entry.expansion
                assert abbr2words(symbol, lang=language) == expected
                continue
            assert abbr2words(symbol, lang=language) == symbol


def test_case_sensitive_near_misses_and_attached_words() -> None:
    assert abbr2words("500 G", lang="en") == "500 G"
    assert abbr2words("500kgtest", lang="en") == "500kgtest"
    assert abbr2words("vitamin C", lang="en") == "vitamin C"
    assert abbr2words("Model T", lang="en") == "Model T"
    assert abbr2words("Plan B", lang="en") == "Plan B"


@pytest.mark.parametrize(
    "source",
    ["A plan", "Plan A", "N. meningitidis", "Vitamin M", "model W"],
)
def test_scientific_single_letter_symbols_do_not_claim_lexical_text(source: str) -> None:
    assert abbr2words(source, lang="en") == source


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("123 N. Main St.", "123 North Main Street."),
        ("123 W. Main St.", "123 West Main Street."),
    ],
)
def test_directional_abbreviations_win_over_periodic_unit_symbols(
    source: str, expected: str
) -> None:
    assert abbr2words(source, lang="en") == expected


def test_inventory_contains_expected_symbols() -> None:
    assert {"g", "m", "ml", "mL", "L", "km/h", "m/s", "°C"} <= unit_symbols("en")
    assert {"€", "EUR", "$", "USD", "£", "GBP"} <= unit_symbols("en")
    assert {"Kč", "CZK", "€", "EUR", "$", "USD", "£", "GBP"} <= unit_symbols("cs")
    assert {"€", "EUR", "$", "USD", "£", "GBP"} <= unit_symbols("es")
    assert {"€", "EUR", "$", "USD", "£", "GBP", "min.", "sec."} <= unit_symbols("fr")
    assert {"€", "EUR", "$", "USD", "£", "GBP"} <= unit_symbols("it")


def test_english_currency_registry_uses_shared_identities_and_metadata() -> None:
    entries = {
        entry.canonical_id: entry for entry in unit_entries("en") if entry.category == "currency"
    }
    assert {
        canonical_id: (entry.symbols, entry.expansion, entry.canonical_symbol)
        for canonical_id, entry in entries.items()
    } == {
        "currency-euro": (("€", "EUR"), "euro", "€"),
        "currency-us-dollar": (("$", "USD"), "US dollar", "$"),
        "currency-pound-sterling": (("£", "GBP"), "pound sterling", "£"),
        "currency-japanese-yen": (("¥", "JPY"), "Japanese yen", "¥"),
        "currency-swiss-franc": (("CHF",), "Swiss franc", "CHF"),
        "currency-indian-rupee": (("₹", "INR"), "Indian rupee", "₹"),
        "currency-south-korean-won": (("₩", "KRW"), "South Korean won", "₩"),
        "currency-mexican-peso": (("MXN",), "Mexican peso", "MXN"),
    }
    assert all(entry.quantity_position == "both" for entry in entries.values())


@pytest.mark.parametrize(
    ("source", "canonical_id", "symbol"),
    [
        ("60 mph", "speed-mile-per-hour", "mph"),
        ("100 kPa", "pressure-kilopascal", "kPa"),
        ("1 atm", "pressure-atmosphere", "atm"),
        ("64 GB", "data-gigabyte", "GB"),
        ("6 L/100km", "fuel-consumption-liter-per-100-kilometer", "L/100km"),
        ("10 m³/s", "flow-cubic-meter-per-second", "m³/s"),
        ("10 m3/s", "flow-cubic-meter-per-second", "m3/s"),
        ("¥5000", "currency-japanese-yen", "¥"),
        ("5000 JPY", "currency-japanese-yen", "JPY"),
        ("30 CHF", "currency-swiss-franc", "CHF"),
        ("₹750", "currency-indian-rupee", "₹"),
        ("₩2500", "currency-south-korean-won", "₩"),
    ],
)
def test_polynorm_identities_preserve_complete_source_spans(
    source: str, canonical_id: str, symbol: str
) -> None:
    matches = tuple(iter_unit_matches(source, "en"))
    assert len(matches) == 1
    match = matches[0]
    assert source[match.start : match.end] == source
    assert match.canonical_id == canonical_id
    assert match.symbol == symbol


@pytest.mark.parametrize("source", ("60 MPH", "100 KPA", "64 Gb", "6 L/100KM", "mph", "GB"))
def test_polynorm_identities_keep_case_and_numeric_guards(source: str) -> None:
    assert tuple(iter_unit_matches(source, "en")) == ()


def test_italian_currency_registry_uses_reviewed_lemmas() -> None:
    entries = {
        entry.canonical_id: entry for entry in unit_entries("it") if entry.category == "currency"
    }
    assert {
        canonical_id: (entry.symbols, entry.expansion, entry.canonical_symbol)
        for canonical_id, entry in entries.items()
    } == {
        "currency-euro": (("€", "EUR"), "euro", "€"),
        "currency-us-dollar": (("$", "USD"), "dollaro statunitense", "$"),
        "currency-pound-sterling": (("£", "GBP"), "sterlina britannica", "£"),
        "currency-japanese-yen": (("¥", "JPY"), "yen giapponese", "¥"),
        "currency-swiss-franc": (("CHF",), "franco svizzero", "CHF"),
        "currency-indian-rupee": (("₹", "INR"), "rupia indiana", "₹"),
        "currency-south-korean-won": (("₩", "KRW"), "won sudcoreano", "₩"),
        "currency-mexican-peso": (("MXN",), "peso messicano", "MXN"),
    }
    assert all(entry.quantity_position == "both" for entry in entries.values())


def test_czech_currency_registry_uses_shared_identities_and_metadata() -> None:
    entries = {
        entry.canonical_id: entry for entry in unit_entries("cs") if entry.category == "currency"
    }
    assert {
        canonical_id: (
            entry.symbols,
            entry.expansion,
            entry.canonical_symbol,
            entry.category,
            entry.quantity_position,
            entry.requires_numeric_value,
        )
        for canonical_id, entry in entries.items()
    } == {
        "currency-czech-koruna": (
            ("Kč", "CZK"),
            "česká koruna",
            "Kč",
            "currency",
            "both",
            True,
        ),
        "currency-euro": (("€", "EUR"), "euro", "€", "currency", "both", True),
        "currency-us-dollar": (
            ("$", "USD"),
            "americký dolar",
            "$",
            "currency",
            "both",
            True,
        ),
        "currency-pound-sterling": (
            ("£", "GBP"),
            "libra šterlinků",
            "£",
            "currency",
            "both",
            True,
        ),
        "currency-japanese-yen": (("¥", "JPY"), "Japanese yen", "¥", "currency", "both", True),
        "currency-swiss-franc": (("CHF",), "Swiss franc", "CHF", "currency", "both", True),
        "currency-indian-rupee": (("₹", "INR"), "Indian rupee", "₹", "currency", "both", True),
        "currency-south-korean-won": (
            ("₩", "KRW"),
            "South Korean won",
            "₩",
            "currency",
            "both",
            True,
        ),
        "currency-mexican-peso": (("MXN",), "Mexican peso", "MXN", "currency", "both", True),
    }


def test_portuguese_currency_registry_uses_reviewed_lemmas_and_metadata() -> None:
    entries = {
        entry.canonical_id: entry for entry in unit_entries("pt") if entry.category == "currency"
    }
    assert {
        canonical_id: (
            entry.symbols,
            entry.expansion,
            entry.canonical_symbol,
            entry.category,
            entry.quantity_position,
            entry.requires_numeric_value,
        )
        for canonical_id, entry in entries.items()
    } == {
        "currency-euro": (("€", "EUR"), "euro", "€", "currency", "both", True),
        "currency-us-dollar": (
            ("$", "USD"),
            "dólar americano",
            "$",
            "currency",
            "both",
            True,
        ),
        "currency-pound-sterling": (
            ("£", "GBP"),
            "libra esterlina",
            "£",
            "currency",
            "both",
            True,
        ),
        "currency-brazilian-real": (("R$", "BRL"), "real", "R$", "currency", "both", True),
        "currency-japanese-yen": (("¥", "JPY"), "Japanese yen", "¥", "currency", "both", True),
        "currency-swiss-franc": (("CHF",), "Swiss franc", "CHF", "currency", "both", True),
        "currency-indian-rupee": (("₹", "INR"), "Indian rupee", "₹", "currency", "both", True),
        "currency-south-korean-won": (
            ("₩", "KRW"),
            "South Korean won",
            "₩",
            "currency",
            "both",
            True,
        ),
        "currency-mexican-peso": (("MXN",), "Mexican peso", "MXN", "currency", "both", True),
    }


def test_all_legacy_unit_spellings_are_in_reviewed_inventory() -> None:
    assert sum(len(spellings) for spellings in CURRENT_UNIT_SPELLINGS.values()) == 116
    for language, spellings in CURRENT_UNIT_SPELLINGS.items():
        assert spellings <= unit_symbols(language)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Attendez 45 min.", "Attendez 45 minute."),
        ("Attendez 45 min. puis partez.", "Attendez 45 minute puis partez."),
        ("Attendez 45 Min.", "Attendez 45 Minute"),
        ("Attendez 45 Min., puis partez.", "Attendez 45 Minute, puis partez."),
    ],
)
def test_dotted_unit_rendering_preserves_only_sentence_final_punctuation(
    source: str, expected: str
) -> None:
    language = "de" if "Min." in source else "fr"
    assert abbr2words(source, lang=language) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("2 kWh", "2 kilowattimme"),
        ("3 Wh", "3 wattimme"),
        ("1 atm", "1 atmosfär"),
        ("4 m³/s", "4 kubikmeter per sekund"),
        ("4 m3/s", "4 kubikmeter per sekund"),
        ("5 mmHg", "5 millimeter kvicksilver"),
        ("2 mol", "2 mol"),
        ("3 mph", "3 mile per timme"),
        ("6 L/100km", "6 liter per 100 kilometer"),
    ],
)
def test_swedish_polynorm_unit_labels(source: str, expected: str) -> None:
    assert abbr2words(source, lang="sv") == expected


def test_swedish_polynorm_units_have_explicit_labels() -> None:
    expected = {
        "speed-mile-per-hour": "mile per timme",
        "pressure-pascal": "pascal",
        "pressure-kilopascal": "kilopascal",
        "pressure-atmosphere": "atmosfär",
        "data-byte": "byte",
        "data-kilobyte": "kilobyte",
        "data-megabyte": "megabyte",
        "data-gigabyte": "gigabyte",
        "fuel-consumption-liter-per-100-kilometer": "liter per 100 kilometer",
        "flow-cubic-meter-per-second": "kubikmeter per sekund",
        "power-watt": "watt",
        "power-kilowatt": "kilowatt",
        "energy-watt-hour": "wattimme",
        "energy-kilowatt-hour": "kilowattimme",
        "frequency-hertz": "hertz",
        "frequency-kilohertz": "kilohertz",
        "frequency-megahertz": "megahertz",
        "frequency-gigahertz": "gigahertz",
        "length-nanometer": "nanometer",
        "current-ampere": "ampere",
        "current-milliampere": "milliampere",
        "charge-milliampere-hour": "milliamperetimme",
        "voltage-volt": "volt",
        "luminous-flux-lumen": "lumen",
        "force-newton": "newton",
        "energy-joule": "joule",
        "pressure-millimeter-mercury": "millimeter kvicksilver",
        "amount-mole": "mol",
        "concentration-molar": "molar",
    }
    entries = {entry.canonical_id: entry for entry in unit_entries("sv")}
    assert {canonical_id: entries[canonical_id].expansion for canonical_id in expected} == expected


@pytest.mark.parametrize(
    ("source", "canonical_id", "expansion"),
    [
        ("50 kr", "currency-swedish-krona", "svensk krona"),
        ("50 SEK", "currency-swedish-krona", "svensk krona"),
        ("100 JPY", "currency-japanese-yen", "japansk yen"),
        ("20 CHF", "currency-swiss-franc", "schweizisk franc"),
        ("500 INR", "currency-indian-rupee", "indisk rupie"),
        ("1000 KRW", "currency-south-korean-won", "sydkoreansk won"),
        ("250 MXN", "currency-mexican-peso", "mexikansk peso"),
    ],
)
def test_swedish_currency_matches_preserve_localized_identity(
    source: str, canonical_id: str, expansion: str
) -> None:
    matches = tuple(iter_unit_matches(source, "sv"))
    assert len(matches) == 1
    assert matches[0].canonical_id == canonical_id
    assert matches[0].expansion == expansion
    assert matches[0].category == "currency"


def test_swedish_currency_symbols_share_one_structured_entry() -> None:
    entries = [
        entry for entry in unit_entries("sv") if entry.canonical_id == "currency-swedish-krona"
    ]
    assert len(entries) == 1
    assert entries[0].symbols == ("kr", "SEK")
    assert entries[0].canonical_symbol == "SEK"


def test_russian_aliases_reuse_existing_canonical_identities() -> None:
    entries = unit_entries("ru")
    assert not any(
        entry.canonical_id is not None
        and ("russian" in entry.canonical_id or "cyrillic" in entry.canonical_id)
        for entry in entries
    )
    aliases = {symbol: entry.canonical_id for entry in entries for symbol in entry.symbols}
    assert {
        aliases["кг"],
        aliases["Гц"],
        aliases["Вт"],
        aliases["В"],
        aliases["кПа"],
    } == {
        "mass-kilogram",
        "frequency-hertz",
        "power-watt",
        "voltage-volt",
        "pressure-kilopascal",
    }
    assert all(entry.canonical_id != "concentration-molar" for entry in entries)


def test_russian_polynorm_currency_labels_are_localized() -> None:
    expected = {
        "currency-japanese-yen": "японская иена",
        "currency-swiss-franc": "швейцарский франк",
        "currency-indian-rupee": "индийская рупия",
        "currency-south-korean-won": "южнокорейская вона",
        "currency-mexican-peso": "мексиканское песо",
    }
    entries = {
        entry.canonical_id: entry for entry in unit_entries("ru") if entry.category == "currency"
    }
    assert {canonical_id: entries[canonical_id].expansion for canonical_id in expected} == expected
