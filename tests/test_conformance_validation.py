from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from conformance.tooling.loader import CorpusValidationError, load_records
from conformance.tooling.validate import select_records, validate_corpus

ROOT = Path(__file__).resolve().parents[1]
CASE_PATH = "cases/en/cases.toml"


def _case(
    case_id: str = "en-case",
    *,
    locale: str = "en",
    input_text: str = "word",
    outputs: tuple[str, ...] = ("word",),
    extra: str = "",
) -> str:
    output_values = ", ".join(json.dumps(value, ensure_ascii=False) for value in outputs)
    return (
        '[defaults]\noperation = "expand"\n\n'
        "[[test]]\n"
        f"id = {json.dumps(case_id)}\n"
        f"input = {json.dumps(input_text, ensure_ascii=False)}\n"
        f"outputs = [{output_values}]\n"
        f"locale = {json.dumps(locale)}\n"
        f"{extra}"
    )


def _combine_cases(*contents: str) -> str:
    bodies = [content.split("[[test]]\n", 1)[1] for content in contents]
    return '[defaults]\noperation = "expand"\n\n[[test]]\n' + "\n[[test]]\n".join(bodies)


def _make_corpus(
    base: Path,
    *,
    locales: dict[str, dict[str, Any]] | None = None,
    files: dict[str, str] | None = None,
    aliases: dict[str, str] | None = None,
    schema_version: int = 1,
    case_version: int = 1,
) -> Path:
    root = base / "corpus"
    conformance = root / "conformance"
    schemas = conformance / "schemas"
    schemas.mkdir(parents=True)
    for schema in (ROOT / "conformance" / "schemas").glob("*.json"):
        shutil.copyfile(schema, schemas / schema.name)
    cases = conformance / "cases"
    cases.mkdir()

    if files is None:
        files = {CASE_PATH: _case()}
    if locales is None:
        locales = {
            "en": {
                "maturity": "stable",
                "required_files": [CASE_PATH],
                "optional_files": [],
                "required_ids": ["en-case"],
            }
        }
    lines = [f"schema_version = {schema_version}", f"case_version = {case_version}", ""]
    for family, config in sorted(locales.items()):
        lines.extend(
            [
                f"[locales.{family}]",
                f"maturity = {json.dumps(config.get('maturity', 'planned'))}",
                f"required_files = {json.dumps(config.get('required_files', []))}",
                f"optional_files = {json.dumps(config.get('optional_files', []))}",
                f"required_ids = {json.dumps(config.get('required_ids', []))}",
            ]
        )
    lines.append("[locale_aliases]")
    for alias, family in sorted((aliases or {}).items()):
        lines.append(f"{alias} = {json.dumps(family)}")
    (conformance / "manifest.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    for relative, content in files.items():
        path = conformance / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return root


def _en_config(
    files: list[str] | None = None,
    ids: list[str] | None = None,
    maturity: str = "stable",
) -> dict[str, Any]:
    return {
        "maturity": maturity,
        "required_files": files if files is not None else [CASE_PATH],
        "optional_files": [],
        "required_ids": ids if ids is not None else ["en-case"],
    }


def test_valid_minimal_corpus_preserves_exact_unicode_and_empty_strings(tmp_path: Path) -> None:
    content = _case(
        "en-exact", input_text="", outputs=("", "x\u00a0e\u0301"), extra="context = false\n"
    )
    root = _make_corpus(
        tmp_path,
        locales={"en": _en_config(ids=["en-exact"])},
        files={CASE_PATH: content},
    )

    report = validate_corpus(root)

    assert report.errors == ()
    assert report.records[0].values["input"] == ""
    assert report.records[0].values["outputs"] == ["", "x\u00a0e\u0301"]
    assert report.records[0].values["context"] is False
    assert report.by_family == {"en": 1}
    assert report.by_maturity == {"stable": 1, "development": 0, "planned": 0}


def test_shallow_override_replaces_default_false_without_truthiness_merge(tmp_path: Path) -> None:
    content = (
        '[defaults]\noperation = "expand"\nlocale = "en"\ncontext = true\n\n'
        '[[test]]\nid = "en-false"\ninput = "x"\noutputs = ["x"]\ncontext = false\n'
    )
    root = _make_corpus(
        tmp_path,
        locales={"en": _en_config(ids=["en-false"])},
        files={CASE_PATH: content},
    )

    report = validate_corpus(root)

    assert report.errors == ()
    assert report.records[0].values["context"] is False


def test_raw_and_effective_schema_reject_unknown_fields_and_wrong_types(tmp_path: Path) -> None:
    content = _case("en-invalid", extra="context = 1\nunknown_option = true\n")
    root = _make_corpus(
        tmp_path,
        locales={"en": _en_config(ids=["en-invalid"])},
        files={CASE_PATH: content},
    )

    errors = "\n".join(validate_corpus(root).errors)

    assert "unknown_option" in errors
    assert "context" in errors
    assert "expected" in errors and "actual" in errors


def test_raw_case_requires_id_input_and_nonempty_outputs(tmp_path: Path) -> None:
    content = (
        '[defaults]\nlocale = "en"\noperation = "expand"\n[[test]]\ninput = "x"\noutputs = []\n'
    )
    root = _make_corpus(tmp_path, locales={"en": _en_config(ids=[])}, files={CASE_PATH: content})

    errors = "\n".join(validate_corpus(root).errors)

    assert "required" in errors
    assert "minItems" in errors


def test_global_duplicate_ids_are_rejected_across_files(tmp_path: Path) -> None:
    second = "cases/en/second.toml"
    root = _make_corpus(
        tmp_path,
        locales={"en": _en_config([CASE_PATH, second], ["en-case"])},
        files={CASE_PATH: _case(), second: _case()},
    )

    errors = "\n".join(validate_corpus(root).errors)

    assert "globally unique ID" in errors


def test_duplicate_requests_allow_only_shared_migration_notes_and_ignore_output_order(
    tmp_path: Path,
) -> None:
    note = 'note = "migration-duplicate: retained source assertions"\n'
    first = _case("en-one", outputs=("a", "b"), extra=note)
    second = _case("en-two", outputs=("b", "a"), extra="context = true\n" + note)
    root = _make_corpus(
        tmp_path,
        locales={"en": _en_config(ids=["en-one", "en-two"])},
        files={CASE_PATH: _combine_cases(first, second)},
    )

    assert validate_corpus(root).errors == ()


def test_duplicate_requests_without_approval_or_with_conflicting_outputs_fail(
    tmp_path: Path,
) -> None:
    first = _case("en-one", outputs=("a",))
    second = _case("en-two", outputs=("b",))
    root = _make_corpus(
        tmp_path,
        locales={"en": _en_config(ids=["en-one", "en-two"])},
        files={CASE_PATH: _combine_cases(first, second)},
    )

    errors = "\n".join(validate_corpus(root).errors)

    assert "conflicts" in errors
    assert "migration-duplicate" not in errors


def test_duplicate_identical_request_needs_same_migration_note(tmp_path: Path) -> None:
    root = _make_corpus(
        tmp_path,
        locales={"en": _en_config(ids=["en-one", "en-two"])},
        files={CASE_PATH: _combine_cases(_case("en-one"), _case("en-two"))},
    )

    errors = "\n".join(validate_corpus(root).errors)

    assert "shared migration-duplicate:" in errors


def test_missing_stable_obligations_are_errors_and_development_gaps(tmp_path: Path) -> None:
    missing = "cases/en/missing.toml"
    stable = _make_corpus(
        tmp_path / "stable",
        locales={"en": _en_config([missing], ["en-missing"])},
        files={},
    )
    development = _make_corpus(
        tmp_path / "development",
        locales={"en": _en_config([missing], ["en-missing"], "development")},
        files={},
    )

    stable_report = validate_corpus(stable)
    development_report = validate_corpus(development)

    assert any("missing required file" in error for error in stable_report.errors)
    assert any("missing required test ID" in error for error in stable_report.errors)
    assert development_report.errors == ()
    assert any("missing required file" in gap for gap in development_report.gaps)
    assert any("missing required test ID" in gap for gap in development_report.gaps)


def test_absent_optional_file_is_permitted(tmp_path: Path) -> None:
    optional = "cases/en/optional.toml"
    root = _make_corpus(
        tmp_path,
        locales={"en": {**_en_config(), "optional_files": [optional]}},
    )

    report = validate_corpus(root)

    assert report.errors == ()
    assert report.gaps == ()


@pytest.mark.parametrize(
    "path",
    ["/tmp/cases.toml", "cases/en/../secret.toml", "cases/de/wrong-family.toml", "C:/outside.toml"],
)
def test_unsafe_and_cross_family_manifest_paths_fail(tmp_path: Path, path: str) -> None:
    root = _make_corpus(
        tmp_path,
        locales={"en": _en_config([path], [])},
        files={},
    )

    assert "expected" in "\n".join(validate_corpus(root).errors)


def test_unknown_directory_and_unlisted_case_file_fail(tmp_path: Path) -> None:
    root = _make_corpus(tmp_path)
    unknown = root / "conformance" / "cases" / "xx"
    unknown.mkdir()
    (root / "conformance" / "cases" / "en" / "other.toml").write_text(
        _case("en-other"), encoding="utf-8"
    )

    errors = "\n".join(validate_corpus(root).errors)

    assert "unknown locale directory" in errors
    assert "unlisted corpus file" in errors


def test_symlink_case_file_is_rejected(tmp_path: Path) -> None:
    root = _make_corpus(
        tmp_path,
        locales={"en": _en_config([CASE_PATH], ["en-case"])},
        files={},
    )
    target = tmp_path / "outside.toml"
    target.write_text(_case(), encoding="utf-8")
    case_path = root / "conformance" / CASE_PATH
    case_path.parent.mkdir(parents=True, exist_ok=True)
    case_path.symlink_to(target)

    assert "symlink is not allowed" in "\n".join(validate_corpus(root).errors)


def test_malformed_toml_and_unsupported_manifest_version_are_reported(tmp_path: Path) -> None:
    malformed = _make_corpus(
        tmp_path / "malformed",
        locales={"en": _en_config()},
        files={CASE_PATH: "[[test]\n"},
    )
    version = _make_corpus(tmp_path / "version", case_version=2)

    assert "TOMLDecodeError" in "\n".join(validate_corpus(malformed).errors)
    assert "case_version: expected 1" in "\n".join(validate_corpus(version).errors)


def test_remote_schema_references_are_rejected_without_resolution(tmp_path: Path) -> None:
    root = _make_corpus(tmp_path)
    raw_schema = root / "conformance" / "schemas" / "cases.raw.schema.json"
    schema = json.loads(raw_schema.read_text(encoding="utf-8"))
    schema["properties"]["test"] = {"$ref": "https://example.invalid/schema.json"}
    raw_schema.write_text(json.dumps(schema), encoding="utf-8")

    errors = "\n".join(validate_corpus(root).errors)

    assert "expected a local JSON pointer" in errors


def test_required_id_in_another_family_is_rejected(tmp_path: Path) -> None:
    de_path = "cases/de/de.toml"
    root = _make_corpus(
        tmp_path,
        locales={
            "de": {
                "maturity": "development",
                "required_files": [de_path],
                "optional_files": [],
                "required_ids": ["en-case"],
            },
            "en": _en_config(),
        },
        files={CASE_PATH: _case(), de_path: _case("de-case", locale="de")},
    )

    assert "expected family 'de', actual family 'en'" in "\n".join(validate_corpus(root).errors)


def test_family_exact_and_repeated_filters_select_after_validation(tmp_path: Path) -> None:
    en_path = "cases/en/cases.toml"
    de_path = "cases/de/cases.toml"
    fr_path = "cases/fr/cases.toml"
    root = _make_corpus(
        tmp_path,
        locales={
            "de": {
                "maturity": "development",
                "required_files": [de_path],
                "optional_files": [],
                "required_ids": ["de-case"],
            },
            "en": _en_config(ids=["en-us", "en-gb"]),
            "fr": {
                "maturity": "planned",
                "required_files": [fr_path],
                "optional_files": [],
                "required_ids": ["fr-case"],
            },
        },
        files={
            en_path: _combine_cases(_case("en-us", locale="en-US"), _case("en-gb", locale="en_GB")),
            de_path: _case("de-case", locale="de"),
            fr_path: _case("fr-case", locale="fr"),
        },
    )
    report = validate_corpus(root)
    manifest = {
        "locales": {"de": {}, "en": {}, "fr": {}},
        "locale_aliases": {},
    }

    assert len(select_records(report.records, manifest["locales"], {}, ["en"])) == 2
    assert [r.id for r in select_records(report.records, manifest["locales"], {}, ["en-US"])] == [
        "en-us"
    ]
    assert len(select_records(report.records, manifest["locales"], {}, ["en-US", "en-GB"])) == 2
    assert (
        len(select_records(report.records, manifest["locales"], {}, include_development=True)) == 3
    )
    assert all(
        record.family != "fr"
        for record in select_records(
            report.records, manifest["locales"], {}, include_development=True
        )
    )

    all_records = select_records(report.records, manifest["locales"], {}, include_all=True)
    assert len(all_records) == 4
    assert {record.maturity for record in all_records} == {"stable", "development", "planned"}


def test_unknown_or_empty_selection_fails(tmp_path: Path) -> None:
    root = _make_corpus(tmp_path)
    report = validate_corpus(root)
    locales = {"en": {}}

    with pytest.raises(ValueError, match="unknown locale selection"):
        select_records(report.records, locales, {}, ["fr"])
    with pytest.raises(ValueError, match="no executable"):
        select_records(report.records, {"en": {}, "de": {}}, {}, ["de"])
    with pytest.raises(ValueError, match="must not be empty"):
        select_records(report.records, locales, {}, [])


def test_invalid_unselected_file_blocks_loader_selection(tmp_path: Path) -> None:
    en_path = "cases/en/cases.toml"
    de_path = "cases/de/cases.toml"
    root = _make_corpus(
        tmp_path,
        locales={
            "de": {
                "maturity": "development",
                "required_files": [de_path],
                "optional_files": [],
                "required_ids": ["de-case"],
            },
            "en": _en_config(),
        },
        files={
            en_path: _case(),
            de_path: _case("de-case", locale="de", extra="unknown = true\n"),
        },
    )

    with pytest.raises(CorpusValidationError, match="unknown"):
        load_records(root, locales=["en"])


def test_cli_json_is_deterministic_and_works_outside_repository(tmp_path: Path) -> None:
    root = _make_corpus(tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir()
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    command = [
        sys.executable,
        "-m",
        "conformance.tooling.validate",
        "--root",
        str(root),
        "--locale",
        "en",
        "--json",
    ]

    first = subprocess.run(
        command, cwd=outside, env=env, capture_output=True, text=True, check=True
    )
    second = subprocess.run(
        command, cwd=outside, env=env, capture_output=True, text=True, check=True
    )

    assert first.stdout == second.stdout
    assert json.loads(first.stdout)["selected_count"] == 1


def test_validator_and_loader_import_without_runtime_package(tmp_path: Path) -> None:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; sys.modules['abbr2words'] = None; "
            "import conformance.tooling.validate, conformance.tooling.loader",
        ],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr


def test_every_local_schema_is_valid_and_taplo_matches_raw_fields(tmp_path: Path) -> None:
    from jsonschema import Draft4Validator, Draft202012Validator

    root = _make_corpus(tmp_path)
    schemas = root / "conformance" / "schemas"
    manifest_schema = json.loads((schemas / "manifest.schema.json").read_text(encoding="utf-8"))
    raw_schema = json.loads((schemas / "cases.raw.schema.json").read_text(encoding="utf-8"))
    effective_schema = json.loads(
        (schemas / "cases.effective.schema.json").read_text(encoding="utf-8")
    )
    taplo_schema = json.loads((schemas / "cases.taplo.schema.json").read_text(encoding="utf-8"))

    Draft202012Validator.check_schema(manifest_schema)
    Draft202012Validator.check_schema(raw_schema)
    Draft202012Validator.check_schema(effective_schema)
    Draft4Validator.check_schema(taplo_schema)
    assert set(raw_schema["$defs"]["request"]["properties"]) == set(
        taplo_schema["definitions"]["request"]["properties"]
    )
    assert set(raw_schema["$defs"]["test"]["properties"]) == set(
        taplo_schema["definitions"]["test"]["properties"]
    )


def test_malformed_manifest_types_are_diagnostics_not_tracebacks(tmp_path: Path) -> None:
    root = _make_corpus(tmp_path)
    manifest = root / "conformance" / "manifest.toml"
    manifest.write_text(
        "schema_version = 1\ncase_version = 1\n[locales.en]\n"
        "maturity = []\nrequired_files = []\noptional_files = []\nrequired_ids = []\n"
        "[locale_aliases]\neng = []\n",
        encoding="utf-8",
    )

    report = validate_corpus(root)

    assert report.errors
    assert any("string alias target" in error for error in report.errors)


@pytest.mark.parametrize("locale", ["not-a-locale", "zz"])
def test_invalid_locale_syntax_and_undeclared_family_fail(tmp_path: Path, locale: str) -> None:
    case_id = "en-invalid-locale"
    root = _make_corpus(
        tmp_path,
        locales={"en": _en_config(ids=[case_id])},
        files={CASE_PATH: _case(case_id, locale=locale)},
    )

    errors = "\n".join(validate_corpus(root).errors)

    assert "locale" in errors
    assert "expected" in errors and "actual" in errors


def test_requested_locale_and_behavior_mode_keep_requests_distinct(tmp_path: Path) -> None:
    first = _case("en-default", locale="en", input_text="same")
    second = _case("en-region", locale="en-US", input_text="same")
    third = _case(
        "en-mode",
        locale="en",
        input_text="same",
        extra='initialism_mode = "conservative_undotted"\n',
    )
    root = _make_corpus(
        tmp_path,
        locales={"en": _en_config(ids=["en-default", "en-region", "en-mode"])},
        files={CASE_PATH: _combine_cases(first, second, third)},
    )

    assert validate_corpus(root).errors == ()


def test_cli_invalid_corpus_exits_nonzero_with_json_diagnostics(tmp_path: Path) -> None:
    root = _make_corpus(
        tmp_path,
        locales={"en": _en_config(ids=["en-invalid"])},
        files={CASE_PATH: _case("en-invalid", extra="unknown = true\n")},
    )
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")

    result = subprocess.run(
        [sys.executable, "-m", "conformance.tooling.validate", "--root", str(root), "--json"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 1
    assert "Traceback" not in result.stderr
    assert json.loads(result.stdout)["errors"]


def test_legacy_locale_alias_is_owned_by_family_and_stored_verbatim(tmp_path: Path) -> None:
    case_id = "en-legacy-alias"
    root = _make_corpus(
        tmp_path,
        locales={"en": _en_config(ids=[case_id])},
        files={CASE_PATH: _case(case_id, locale="eng")},
        aliases={"eng": "en"},
    )

    report = validate_corpus(root)

    assert report.errors == ()
    assert report.records[0].values["locale"] == "eng"


def test_unresolved_local_schema_reference_is_reported(tmp_path: Path) -> None:
    root = _make_corpus(tmp_path)
    raw_schema = root / "conformance" / "schemas" / "cases.raw.schema.json"
    schema = json.loads(raw_schema.read_text(encoding="utf-8"))
    schema["properties"]["test"] = {"$ref": "#/$defs/not-present"}
    raw_schema.write_text(json.dumps(schema), encoding="utf-8")

    errors = "\n".join(validate_corpus(root).errors)

    assert "expected a resolvable local pointer" in errors


def test_pytest_rejects_empty_conformance_selection_during_collection() -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "tests/test_conformance.py",
            "--conformance-locale",
            "fr",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert "conformance collection failed" in output
    assert "no executable conformance cases selected" in output


def test_conformance_filter_is_ignored_without_conformance_test_selection() -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "tests/test_api.py::test_context_mode_is_respected_independent_of_call_order",
            "--conformance-locale",
            "unknown-family",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
