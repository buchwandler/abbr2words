"""Inventory English Lexhint senses tagged as initialisms."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

from abbr2words import abbr2words_with_replacements, iter_initialism_diagnostics

_INITIALISM_TAG = "initialism"
_ABBREVIATION_TAG = "abbreviation"
_UNDOTTED_ASCII = re.compile(r"[A-Z]{2,8}\Z")
_DOTTED_ASCII = re.compile(r"(?:[A-Z]\.){2,8}\Z")


def _json_value(value: Any) -> Any:
    if is_dataclass(value):
        return _json_value(asdict(value))
    if isinstance(value, Mapping):
        return {str(key): _json_value(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_json_value(item) for item in value]
    if isinstance(value, (set, frozenset)):
        return sorted(_json_value(item) for item in value)
    if isinstance(value, Path):
        return str(value)
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    raise TypeError(f"cannot serialize Lexhint inventory value of type {type(value).__name__}")


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _form_features(word: str) -> tuple[str, ...]:
    features: list[str] = []
    if "." in word:
        features.append("dotted")
    if not word.isascii():
        features.append("non_ascii")
    if any(character.isupper() for character in word) and any(
        character.islower() for character in word
    ):
        features.append("mixed_case")
    if any(character.isdigit() for character in word):
        features.append("contains_digits")
    if any(not character.isalnum() and character != "." for character in word):
        features.append("contains_separator")
    if not (_UNDOTTED_ASCII.fullmatch(word) or _DOTTED_ASCII.fullmatch(word)):
        features.append("unsupported_generic_shape")
    return tuple(features)


def _candidate_key(candidate: Mapping[str, Any]) -> str:
    return _canonical(candidate)


def _candidate_sort_key(candidate: Mapping[str, Any]) -> tuple[Any, ...]:
    word = str(candidate["word"])
    entry = candidate["entry"]
    sense = candidate["sense"]
    return (
        word.casefold(),
        word,
        str(candidate["pos"]),
        str(entry.get("etymology_number") or ""),
        int(candidate["sense_index"]),
        str(sense.get("sense_id") or ""),
        _candidate_key(candidate),
    )


def build_inventory(
    entries: Iterable[Any], *, dataset_provenance: Mapping[str, Any]
) -> dict[str, Any]:
    """Build a deterministic report from Lexhint dictionary entry objects.

    This function consumes an already-open local Lexhint iterator. It does not
    open or download datasets, which keeps fixture tests independent of Lexhint
    and prevents accidental network access.
    """
    source_entry_count = 0
    tag_totals: Counter[str] = Counter()
    candidates_by_key: dict[str, dict[str, Any]] = {}
    related_by_key: dict[str, dict[str, Any]] = {}
    candidate_entry_keys: set[str] = set()
    initialism_words: set[str] = set()

    for entry in entries:
        source_entry_count += 1
        selected_senses: list[tuple[int, bool]] = []
        for sense_index, sense in enumerate(entry.senses):
            tags = tuple(str(tag) for tag in sense.tags)
            tag_totals.update(set(tags))
            is_initialism = _INITIALISM_TAG in tags
            is_abbreviation_only = _ABBREVIATION_TAG in tags and not is_initialism
            if is_initialism or is_abbreviation_only:
                selected_senses.append((sense_index, is_initialism))
        if not selected_senses:
            continue

        entry_data = _json_value(entry)
        senses = entry_data.pop("senses")
        entry_signature = _canonical(entry_data)
        word = str(entry_data["word"])
        features = list(_form_features(word))
        for sense_index, is_initialism in selected_senses:
            sense = senses[sense_index]
            record = {
                "word": word,
                "pos": str(entry_data["pos"]),
                "entry": entry_data,
                "sense_index": sense_index,
                "sense": sense,
                "features": features,
            }
            key = _candidate_key(record)
            if is_initialism:
                candidates_by_key.setdefault(key, record)
                candidate_entry_keys.add(entry_signature)
                initialism_words.add(word)
            else:
                related_by_key.setdefault(key, record)

    related_abbreviation_senses = [
        candidate for candidate in related_by_key.values() if candidate["word"] in initialism_words
    ]
    related_abbreviation_senses.sort(key=_candidate_sort_key)

    candidates = sorted(candidates_by_key.values(), key=_candidate_sort_key)
    by_word: dict[str, dict[str, int | set[str]]] = defaultdict(
        lambda: {"candidate_sense_count": 0, "related_abbreviation_sense_count": 0, "pos": set()}
    )
    for candidate in candidates:
        stats = by_word[candidate["word"]]
        stats["candidate_sense_count"] = int(stats["candidate_sense_count"]) + 1
        pos_values = stats["pos"]
        assert isinstance(pos_values, set)
        pos_values.add(candidate["pos"])
    for candidate in related_abbreviation_senses:
        stats = by_word[candidate["word"]]
        stats["related_abbreviation_sense_count"] = (
            int(stats["related_abbreviation_sense_count"]) + 1
        )
        pos_values = stats["pos"]
        assert isinstance(pos_values, set)
        pos_values.add(candidate["pos"])

    ambiguous_entries = []
    for word, stats in sorted(by_word.items(), key=lambda item: (item[0].casefold(), item[0])):
        sense_count = int(stats["candidate_sense_count"])
        related_count = int(stats["related_abbreviation_sense_count"])
        if sense_count + related_count < 2:
            continue
        pos_values = stats["pos"]
        assert isinstance(pos_values, set)
        ambiguous_entries.append(
            {
                "word": word,
                "candidate_sense_count": sense_count,
                "related_abbreviation_sense_count": related_count,
                "parts_of_speech": sorted(pos_values),
            }
        )

    unsupported_by_word: dict[str, list[str]] = {}
    for candidate in candidates:
        features = candidate["features"]
        if "unsupported_generic_shape" in features:
            unsupported_by_word.setdefault(candidate["word"], features)
    unsupported_forms = [
        {"word": word, "features": features}
        for word, features in sorted(
            unsupported_by_word.items(), key=lambda item: (item[0].casefold(), item[0])
        )
    ]

    return {
        "dataset": _json_value(dataset_provenance),
        "coverage": {
            "selection": "English dictionary senses tagged exactly 'initialism'.",
            "related_senses": (
                "Non-initialism senses tagged 'abbreviation' are listed separately only for "
                "headwords that also have an initialism-tagged sense."
            ),
            "limits": [
                "Coverage is limited to the selected local dataset, its capabilities, and its retained source labels.",
                "Lexhint tags and pronunciations are lexical evidence, not confirmed spoken output.",
                "Tag-only enumeration does not cover every abbreviation sense or every spoken initialism.",
            ],
        },
        "summary": {
            "source_entry_count": source_entry_count,
            "candidate_entry_count": len(candidate_entry_keys),
            "candidate_sense_count": len(candidates),
            "related_abbreviation_sense_count": len(related_abbreviation_senses),
            "ambiguous_entry_count": len(ambiguous_entries),
            "unsupported_form_count": len(unsupported_forms),
            "tagged_sense_totals": dict(sorted(tag_totals.items())),
        },
        "candidates": candidates,
        "related_abbreviation_senses": related_abbreviation_senses,
        "ambiguous_entries": ambiguous_entries,
        "unsupported_forms": unsupported_forms,
    }


_INITIALISM_MODES = ("dotted_only", "conservative_undotted", "spell_undotted")
_FALLBACK_RULES = {
    "abbr:initialism",
    "abbr:initialism-conservative",
    "abbr:initialism-undotted",
}


def _run_policy(word: str, mode: str, registered_mode: str) -> dict[str, Any]:
    result = abbr2words_with_replacements(
        word,
        lang="en",
        initialism_mode=mode,
        registered_initialism_mode=registered_mode,
    )
    diagnostics = tuple(
        iter_initialism_diagnostics(
            word,
            language="en",
            initialism_mode=mode,
            registered_initialism_mode=registered_mode,
        )
    )
    replacements = [
        {
            "start": item.start,
            "end": item.end,
            "matched_text": item.matched_text,
            "text": item.text,
            "source": item.source,
            "entry_id": item.entry_id,
            "kind": getattr(item.kind, "value", item.kind),
        }
        for item in result.replacements
    ]
    diagnostic_rows = [
        {
            "start": item.start,
            "end": item.end,
            "source_text": item.source_text,
            "candidate_kind": item.candidate_kind,
            "decision": item.decision,
            "reason": item.reason,
            "registered_entry_id": item.registered_entry_id,
        }
        for item in diagnostics
    ]
    if diagnostics:
        decision = diagnostics[0].decision
        reason = diagnostics[0].reason
    elif replacements:
        decision = "accepted"
        reason = (
            "registered-replacement"
            if any(item["source"] not in _FALLBACK_RULES for item in replacements)
            else "replacement"
        )
    else:
        decision = "preserved"
        reason = "no-replacement"

    return {
        "mode": mode,
        "registered_initialism_mode": registered_mode,
        "output": result.text,
        "decision": decision,
        "reason": reason,
        "diagnostics": diagnostic_rows,
        "replacements": replacements,
    }


def _expected_case_index(
    expected_cases: Iterable[Mapping[str, Any]],
) -> dict[tuple[str, str, str], dict[str, Any]]:
    index: dict[tuple[str, str, str], dict[str, Any]] = {}
    for case in expected_cases:
        word = str(case["word"])
        mode = str(case["mode"])
        registered_mode = str(case.get("registered_initialism_mode", "expand"))
        if mode not in _INITIALISM_MODES:
            raise ValueError(f"unsupported initialism mode in expected case: {mode}")
        if registered_mode not in {"expand", "spell"}:
            raise ValueError(f"unsupported registered mode in expected case: {registered_mode}")
        key = (word, mode, registered_mode)
        if key in index:
            raise ValueError(f"duplicate expected case for {word!r} in {mode}/{registered_mode}")
        index[key] = dict(case)
    return index


def _classify_evaluation(
    candidate: Mapping[str, Any],
    evaluation: dict[str, Any],
    expected: Mapping[str, Any] | None,
) -> dict[str, Any]:
    if expected is not None:
        expected_output = str(expected["expected_output"])
        evaluation["classification"] = (
            "expected" if evaluation["output"] == expected_output else "failure"
        )
        evaluation["expected_output"] = expected_output
        evaluation["evidence"] = str(expected["rationale"])
        return evaluation

    unsupported_reason = any(
        row["decision"] == "rejected"
        and row["reason"] in {"unsupported-shape", "structured-candidate"}
        for row in evaluation["diagnostics"]
    )
    entry_pronunciations = candidate["entry"].get("pronunciations", ())
    sense_pronunciations = candidate["sense"].get("pronunciations", ())
    if unsupported_reason:
        classification = "unsupported"
        evidence = (
            "The selected policy rejected this source form as an unsupported candidate shape."
        )
    elif entry_pronunciations or sense_pronunciations:
        classification = "review"
        evidence = (
            "Lexhint has pronunciation evidence, but no independently reviewed text expectation "
            "is available; IPA was not converted into expected output."
        )
    else:
        classification = "insufficient_evidence"
        evidence = "No reviewed text expectation or pronunciation evidence is available."
    evaluation["classification"] = classification
    evaluation["evidence"] = evidence
    return evaluation


def evaluate_inventory(
    inventory: Mapping[str, Any], *, expected_cases: Iterable[Mapping[str, Any]] = ()
) -> dict[str, Any]:
    """Evaluate each inventoried sense under documented English initialism policies."""
    expected_by_key = _expected_case_index(expected_cases)
    result = dict(inventory)
    evaluated_candidates: list[dict[str, Any]] = []
    cache: dict[tuple[str, str, str], dict[str, Any]] = {}
    counts: dict[str, dict[str, Counter[str]]] = {
        "default": {mode: Counter() for mode in _INITIALISM_MODES},
        "registered_spelling_opt_in": {mode: Counter() for mode in _INITIALISM_MODES},
    }

    for candidate in inventory["candidates"]:
        evaluated = dict(candidate)
        word = str(candidate["word"])
        for channel, registered_mode in (
            ("default", "expand"),
            ("registered_spelling_opt_in", "spell"),
        ):
            evaluations = []
            for mode in _INITIALISM_MODES:
                key = (word, mode, registered_mode)
                if key not in cache:
                    cache[key] = _run_policy(word, mode, registered_mode)
                evaluation = dict(cache[key])
                expected = expected_by_key.get(key)
                evaluation = _classify_evaluation(candidate, evaluation, expected)
                counts[channel][mode][evaluation["classification"]] += 1
                evaluations.append(evaluation)
            evaluated[channel] = evaluations
        evaluated_candidates.append(evaluated)

    result["candidates"] = evaluated_candidates
    result["benchmark_settings"] = {
        "language": "en",
        "initialism_modes": list(_INITIALISM_MODES),
        "registered_spelling_opt_in": "registered_initialism_mode='spell'",
        "expected_case_count": len(expected_by_key),
    }
    result["evaluation_summary"] = {
        channel: {
            mode: dict(sorted(mode_counts.items()))
            for mode, mode_counts in mode_counts_by_name.items()
        }
        for channel, mode_counts_by_name in counts.items()
    }
    return result


class BenchmarkError(RuntimeError):
    """An actionable local benchmark setup or input error."""


def _open_local_lexicon(dataset_version: str, source_variant: str) -> tuple[Any, Any]:
    try:
        import lexhint
    except ImportError as exc:
        raise BenchmarkError(
            "Lexhint is required for a dataset run. Install it with "
            "`python -m pip install '.[benchmark]'`; install a dataset separately."
        ) from exc

    try:
        lexicon = lexhint.Lexicon(
            "en",
            variant="dictionary",
            source_variant=source_variant,
            dataset_version=dataset_version,
        )
    except (OSError, RuntimeError, ValueError) as exc:
        install_command = (
            "lexhint dataset download en --variant dictionary "
            f"--source-variant {source_variant} --version {dataset_version}"
        )
        raise BenchmarkError(
            f"No usable local Lexhint English dictionary dataset for source "
            f"{source_variant!r}, version {dataset_version!r}. Install it explicitly with "
            f"`{install_command}`. The benchmark never downloads datasets automatically."
        ) from exc

    if "dictionary" not in lexicon.capabilities:
        raise BenchmarkError("The selected local Lexhint artifact has no dictionary capability.")
    return lexhint, lexicon


def _tool_provenance() -> dict[str, Any]:
    import abbr2words

    project_root = Path(__file__).resolve().parents[1]
    revision = None
    worktree_dirty = None
    try:
        revision_result = subprocess.run(
            ["git", "rev-parse", "--short=12", "HEAD"],
            cwd=project_root,
            capture_output=True,
            check=False,
            text=True,
        )
        if revision_result.returncode == 0:
            revision = revision_result.stdout.strip() or None
            status_result = subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=project_root,
                capture_output=True,
                check=False,
                text=True,
            )
            if status_result.returncode == 0:
                worktree_dirty = bool(status_result.stdout.strip())
    except OSError:
        pass

    return {
        "abbr2words_version": abbr2words.__version__,
        "git_revision": revision,
        "git_worktree_dirty": worktree_dirty,
    }


def _load_expected_cases(path: Path) -> list[Mapping[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("cases"), list):
        raise BenchmarkError(f"Expected-case file has no cases array: {path}")
    if payload.get("schema_version") != 1:
        raise BenchmarkError(f"Unsupported expected-case schema in {path}")
    return payload["cases"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Inventory a locally installed English Lexhint dictionary and evaluate abbr2words policies."
    )
    parser.add_argument(
        "--dataset-version",
        required=True,
        help="exact version of an already-installed English dictionary dataset",
    )
    parser.add_argument(
        "--source-variant",
        choices=("native", "english"),
        default="native",
        help="Lexhint Wiktionary source edition (default: native)",
    )
    parser.add_argument(
        "--output",
        default="-",
        help="JSON report path, or '-' for stdout (default: '-')",
    )
    args = parser.parse_args(argv)

    try:
        lexhint, lexicon = _open_local_lexicon(args.dataset_version, args.source_variant)
        dataset_provenance = {
            "language": "en",
            "variant": "dictionary",
            "source_variant": args.source_variant,
            "dataset_version": args.dataset_version,
            "lexhint_package_version": getattr(lexhint, "__version__", None),
            "schema_version": lexicon.schema_version,
            "capabilities": list(lexicon.capabilities),
            "coverage": lexicon.metadata.get("coverage"),
            "artifact_path": str(lexicon.path),
            "metadata": dict(sorted(lexicon.metadata.items())),
        }
        expected_path = Path(__file__).with_name("expected_initialisms.json")
        report = evaluate_inventory(
            build_inventory(lexicon.iter_entries(), dataset_provenance=dataset_provenance),
            expected_cases=_load_expected_cases(expected_path),
        )
        report["benchmark_settings"].update(_tool_provenance())
        output = json.dumps(report, ensure_ascii=False, separators=(",", ":")) + "\n"
        if args.output == "-":
            sys.stdout.write(output)
        else:
            Path(args.output).write_text(output, encoding="utf-8")
    except (BenchmarkError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
