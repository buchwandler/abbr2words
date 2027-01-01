from __future__ import annotations

import pytest

from conformance.tooling.adapter import assert_conforms
from conformance.tooling.validate import CaseRecord


def _record(
    case_id: str = "en-adapter-case",
    *,
    input_text: str = "input",
    outputs: list[str] | None = None,
    **values: object,
) -> CaseRecord:
    request: dict[str, object] = {
        "id": case_id,
        "operation": "expand",
        "locale": "en",
        "input": input_text,
        "outputs": outputs if outputs is not None else ["result"],
    }
    request.update(values)
    return CaseRecord(case_id, "cases/en/adapter.toml", 1, "en", "stable", request)


def test_linguistic_conformance(conformance_case: CaseRecord) -> None:
    assert_conforms(conformance_case)


def test_adapter_forwards_only_allowlisted_request_options(monkeypatch: pytest.MonkeyPatch) -> None:
    import abbr2words

    calls: list[tuple[str, dict[str, object]]] = []

    def fake_expand(text: str, **kwargs: object) -> str:
        calls.append((text, kwargs))
        return "result"

    monkeypatch.setattr(abbr2words, "abbr2words", fake_expand)
    case = _record(
        context=False,
        initialism_mode="conservative_undotted",
        initialism_case="upper",
        registered_initialism_mode="spell",
        note="not forwarded",
    )

    assert_conforms(case)

    assert calls == [
        (
            "input",
            {
                "lang": "en",
                "context": False,
                "initialism_mode": "conservative_undotted",
                "initialism_case": "upper",
                "registered_initialism_mode": "spell",
            },
        )
    ]


def test_adapter_freezes_v1_defaults_when_options_are_omitted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import abbr2words

    captured: dict[str, object] = {}

    def fake_expand(text: str, **kwargs: object) -> str:
        captured.update(kwargs)
        return "result"

    monkeypatch.setattr(abbr2words, "abbr2words", fake_expand)

    assert_conforms(_record())

    assert captured == {
        "lang": "en",
        "context": True,
        "initialism_mode": "dotted_only",
        "initialism_case": "source",
        "registered_initialism_mode": "expand",
    }


def test_adapter_reports_exact_and_visible_whitespace_mismatch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import abbr2words

    monkeypatch.setattr(abbr2words, "abbr2words", lambda text, **kwargs: "a  b")

    with pytest.raises(AssertionError) as error:
        assert_conforms(_record(input_text="a b", outputs=["a b"]))

    message = str(error.value)
    assert "actual='a  b'" in message
    assert "expected=['a b']" in message
    assert "visible actual='a··b'" in message
    assert "visible expected=['a·b']" in message


def test_adapter_propagates_unsupported_runtime_requests(monkeypatch: pytest.MonkeyPatch) -> None:
    import abbr2words

    def reject_request(text: str, **kwargs: object) -> str:
        raise ValueError("unsupported runtime request")

    monkeypatch.setattr(abbr2words, "abbr2words", reject_request)

    with pytest.raises(ValueError, match="unsupported runtime request"):
        assert_conforms(_record())


def test_adapter_rejects_non_string_runtime_results(monkeypatch: pytest.MonkeyPatch) -> None:
    import abbr2words

    def fake_expand(text: str, **kwargs: object) -> object:
        return object()

    monkeypatch.setattr(abbr2words, "abbr2words", fake_expand)

    with pytest.raises(TypeError, match="non-string"):
        assert_conforms(_record())


def test_conformance_results_do_not_depend_on_execution_order(
    conformance_records: tuple[CaseRecord, ...],
) -> None:
    sample = conformance_records[:6]
    for case in sample:
        assert_conforms(case)
    for case in reversed(sample):
        assert_conforms(case)


def test_adapter_resets_shared_registry_state() -> None:
    import abbr2words
    from abbr2words import get_shared_expander, reset_expanders

    source = "Sentinel. works"
    reset_expanders("en")
    try:
        get_shared_expander("en").add_custom_abbreviation("Sentinel.", "polluted")
        assert abbr2words.abbr2words(source, lang="en") == "polluted works"

        assert_conforms(_record(input_text=source, outputs=[source]))
        assert abbr2words.abbr2words(source, lang="en") == source
    finally:
        reset_expanders("en")
