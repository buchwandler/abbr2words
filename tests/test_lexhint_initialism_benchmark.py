from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

from benchmark.initialisms import build_inventory, evaluate_inventory, main


@dataclass(frozen=True)
class SenseFixture:
    glosses: tuple[str, ...] = ()
    topics: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()
    examples: tuple[str, ...] = ()
    synonyms: tuple[str, ...] = ()
    antonyms: tuple[str, ...] = ()
    sense_id: str | None = None
    source_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class EntryFixture:
    word: str
    pos: str
    senses: tuple[SenseFixture, ...]
    forms: tuple[str, ...] = ()
    pronunciations: tuple[str, ...] = ()
    etymology: str | None = None
    etymology_number: str | None = None


def _entry(word: str, *senses: SenseFixture, pronunciations: tuple[str, ...] = ()) -> EntryFixture:
    return EntryFixture(word, "noun", tuple(senses), pronunciations=pronunciations)


def test_inventory_keeps_every_initialism_sense_without_pronunciation() -> None:
    entry = _entry(
        "ID",
        SenseFixture(
            glosses=("identification",),
            tags=("abbreviation", "initialism"),
            sense_id="en:1",
            source_ids=("source:1",),
        ),
        SenseFixture(glosses=("internet domain",), tags=("abbreviation",), sense_id="en:2"),
        SenseFixture(glosses=("verb form",), tags=("verb",), sense_id="en:3"),
    )
    it_entry = _entry("IT", SenseFixture(glosses=("information technology",), tags=("initialism",)))

    report = build_inventory([entry, it_entry], dataset_provenance={"version": "fixture-1"})

    assert report["summary"] == {
        "source_entry_count": 2,
        "candidate_entry_count": 2,
        "candidate_sense_count": 2,
        "related_abbreviation_sense_count": 1,
        "ambiguous_entry_count": 1,
        "unsupported_form_count": 0,
        "tagged_sense_totals": {"abbreviation": 2, "initialism": 2, "verb": 1},
    }
    by_word = {candidate["word"]: candidate for candidate in report["candidates"]}
    assert by_word["ID"]["sense"]["glosses"] == ["identification"]
    assert by_word["ID"]["sense"]["source_ids"] == ["source:1"]
    assert by_word["IT"]["entry"]["pronunciations"] == []
    assert report["related_abbreviation_senses"][0]["sense"]["glosses"] == ["internet domain"]
    assert report["dataset"] == {"version": "fixture-1"}
    assert (
        report["coverage"]["selection"] == "English dictionary senses tagged exactly 'initialism'."
    )


def test_inventory_preserves_display_case_and_marks_unsupported_shapes() -> None:
    entries = [
        _entry("I.D.", SenseFixture(tags=("initialism",))),
        _entry("Id", SenseFixture(tags=("initialism",))),
        _entry("ÉT", SenseFixture(tags=("initialism",))),
        _entry("ID-2", SenseFixture(tags=("initialism",))),
    ]

    report = build_inventory(entries, dataset_provenance={})

    assert [candidate["word"] for candidate in report["candidates"]] == ["I.D.", "Id", "ID-2", "ÉT"]
    unsupported = {item["word"]: item["features"] for item in report["unsupported_forms"]}
    assert set(unsupported) == {"ID-2", "Id", "ÉT"}
    assert "dotted" in report["candidates"][0]["features"]
    assert "mixed_case" in unsupported["Id"]
    assert "non_ascii" in unsupported["ÉT"]


def test_inventory_deduplicates_exact_rows_but_preserves_distinct_evidence() -> None:
    repeated = _entry("IT", SenseFixture(glosses=("information technology",), tags=("initialism",)))
    other_case = _entry("It", SenseFixture(glosses=("pronoun",), tags=("initialism",)))

    first = build_inventory([repeated, other_case, repeated], dataset_provenance={"version": "1"})
    second = build_inventory([repeated, repeated, other_case], dataset_provenance={"version": "1"})

    assert first == second
    assert first["summary"]["source_entry_count"] == 3
    assert first["summary"]["candidate_entry_count"] == 2
    assert first["summary"]["candidate_sense_count"] == 2
    assert {candidate["word"] for candidate in first["candidates"]} == {"IT", "It"}


def test_inventory_reports_empty_dataset_without_inventing_candidates() -> None:
    report = build_inventory([], dataset_provenance={"available": False})

    assert report["candidates"] == []
    assert report["related_abbreviation_senses"] == []
    assert report["unsupported_forms"] == []
    assert report["summary"]["candidate_sense_count"] == 0
    assert report["dataset"] == {"available": False}


def _reviewed_cases() -> list[dict[str, object]]:
    path = Path(__file__).parents[1] / "benchmark" / "expected_initialisms.json"
    return json.loads(path.read_text(encoding="utf-8"))["cases"]


def test_policy_evaluation_keeps_registered_spelling_opt_in_separate() -> None:
    inventory = build_inventory(
        [
            _entry("ID", SenseFixture(glosses=("identification",), tags=("initialism",))),
            _entry("CIA", SenseFixture(glosses=("agency",), tags=("initialism",))),
        ],
        dataset_provenance={"version": "fixture-1"},
    )

    report = evaluate_inventory(inventory, expected_cases=_reviewed_cases())
    by_word = {candidate["word"]: candidate for candidate in report["candidates"]}
    id_default = by_word["ID"]["default"]
    assert [item["output"] for item in id_default] == ["I D", "I D", "I D"]
    assert all(item["classification"] == "expected" for item in id_default)
    assert id_default[0]["replacements"][0] == {
        "start": 0,
        "end": 2,
        "matched_text": "ID",
        "text": "I D",
        "source": "abbr:I.D.",
        "entry_id": "abbr:I.D.",
        "kind": "abbreviation",
    }

    cia_default = by_word["CIA"]["default"][0]
    cia_spelling = by_word["CIA"]["registered_spelling_opt_in"][0]
    assert cia_default["classification"] == "expected"
    assert cia_spelling["classification"] == "expected"
    assert cia_default["reason"] == "registered-semantic"
    assert cia_spelling["reason"] == "registered-spell"
    assert cia_spelling["registered_initialism_mode"] == "spell"
    assert report["benchmark_settings"]["expected_case_count"] == len(_reviewed_cases())


def test_policy_evaluation_distinguishes_failure_review_and_insufficient_evidence() -> None:
    inventory = build_inventory(
        [
            _entry("ID", SenseFixture(tags=("initialism",))),
            _entry("XYZ", SenseFixture(tags=("initialism",)), pronunciations=("IPA: xyz",)),
            _entry("BCR", SenseFixture(tags=("initialism",))),
        ],
        dataset_provenance={},
    )
    wrong_expectation = [
        {
            "word": "ID",
            "mode": "dotted_only",
            "expected_output": "wrong",
            "rationale": "Deliberately incorrect test expectation.",
        }
    ]

    report = evaluate_inventory(inventory, expected_cases=wrong_expectation)
    by_word = {candidate["word"]: candidate for candidate in report["candidates"]}
    assert by_word["ID"]["default"][0]["classification"] == "failure"
    assert by_word["XYZ"]["default"][1]["classification"] == "review"
    assert by_word["BCR"]["default"][0]["classification"] == "unsupported"
    assert by_word["BCR"]["default"][2]["classification"] == "insufficient_evidence"


def test_policy_evaluation_keeps_uppercase_and_lowercase_source_forms_distinct() -> None:
    inventory = build_inventory(
        [
            _entry("IT", SenseFixture(tags=("initialism",))),
            _entry("IDS", SenseFixture(tags=("initialism",))),
            _entry("it", SenseFixture(tags=("initialism",))),
        ],
        dataset_provenance={},
    )

    report = evaluate_inventory(inventory, expected_cases=_reviewed_cases())
    by_word = {candidate["word"]: candidate for candidate in report["candidates"]}
    assert [item["output"] for item in by_word["IT"]["default"]] == ["IT", "IT", "I T"]
    assert [item["output"] for item in by_word["IDS"]["default"]] == ["IDS", "IDS", "I D S"]
    assert [item["output"] for item in by_word["it"]["default"]] == ["it", "it", "it"]
    assert by_word["IT"]["default"][2]["classification"] == "expected"


def test_acronym_tag_alone_is_not_an_initialism_inventory_candidate() -> None:
    report = build_inventory(
        [_entry("NASA", SenseFixture(glosses=("acronym",), tags=("acronym",)))],
        dataset_provenance={},
    )

    assert report["candidates"] == []
    assert report["summary"]["tagged_sense_totals"] == {"acronym": 1}


def test_fixture_evaluations_are_deterministic() -> None:
    inventory = build_inventory(
        [
            _entry("ID", SenseFixture(tags=("initialism",))),
            _entry("IT", SenseFixture(tags=("initialism",))),
        ],
        dataset_provenance={"version": "fixture-1"},
    )

    first = evaluate_inventory(inventory, expected_cases=_reviewed_cases())
    second = evaluate_inventory(inventory, expected_cases=_reviewed_cases())

    assert json.dumps(first, ensure_ascii=False, sort_keys=True) == json.dumps(
        second, ensure_ascii=False, sort_keys=True
    )


def test_cli_reports_missing_local_dataset_without_downloading(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def missing_dataset(*args: object, **kwargs: object) -> None:
        raise ValueError("dataset not installed")

    monkeypatch.setitem(sys.modules, "lexhint", type("Lexhint", (), {"Lexicon": missing_dataset}))
    assert main(["--dataset-version", "not-installed", "--output", "-"]) == 2

    captured = capsys.readouterr()
    assert "No usable local Lexhint English dictionary dataset" in captured.err
    assert "lexhint dataset download en --variant dictionary" in captured.err
    assert "never downloads datasets automatically" in captured.err


def test_cli_reports_missing_optional_lexhint_dependency(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setitem(sys.modules, "lexhint", None)

    assert main(["--dataset-version", "2026.09.09", "--output", "-"]) == 2

    captured = capsys.readouterr()
    assert "Lexhint is required" in captured.err
    assert "'.[benchmark]'" in captured.err
