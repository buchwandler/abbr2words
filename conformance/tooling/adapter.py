"""Execute portable cases through the public Abbr2words API."""

from __future__ import annotations

from .validate import REQUEST_DEFAULTS, CaseRecord

OPTION_DEFAULTS = dict(REQUEST_DEFAULTS)


def _visible(text: str) -> str:
    visible: list[str] = []
    for character in text:
        if character == " ":
            visible.append("·")
        elif character == "\t":
            visible.append("⇥")
        elif character == "\n":
            visible.append("↵\n")
        elif character == "\r":
            visible.append("␍")
        elif character == "\u00a0":
            visible.append("⍽")
        else:
            visible.append(character)
    return "".join(visible)


def expand_case(case: CaseRecord) -> str:
    """Expand one effective case, isolating shared mutable registry state."""
    from abbr2words import abbr2words, reset_expanders

    values = case.values
    if values["operation"] != "expand":
        raise ValueError(f"unsupported conformance operation {values['operation']!r}")
    locale = values["locale"]
    options = {name: values.get(name, default) for name, default in OPTION_DEFAULTS.items()}
    reset_expanders(locale)
    try:
        actual = abbr2words(values["input"], lang=locale, **options)
    finally:
        reset_expanders(locale)
    if not isinstance(actual, str):
        raise TypeError(f"case {case.id!r} returned non-string value {actual!r}")
    return actual


def assert_conforms(case: CaseRecord) -> None:
    """Fail with exact and whitespace-visible diagnostics for a mismatch."""
    actual = expand_case(case)
    expected = case.values["outputs"]
    if actual not in expected:
        request = {
            key: value for key, value in case.values.items() if key not in {"id", "note", "outputs"}
        }
        expected_visible = [_visible(value) for value in expected]
        raise AssertionError(
            f"conformance case {case.id!r} failed\n"
            f"request={request!r}\n"
            f"actual={actual!r}\n"
            f"expected={expected!r}\n"
            f"visible actual={_visible(actual)!r}\n"
            f"visible expected={expected_visible!r}"
        )
