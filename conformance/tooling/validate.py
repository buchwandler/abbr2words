"""Validate the portable Abbr2words conformance corpus offline."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib  # type: ignore[no-redef]

from jsonschema import Draft4Validator, Draft202012Validator
from jsonschema.exceptions import SchemaError

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_FILES = {
    "manifest": ("manifest.schema.json", Draft202012Validator),
    "raw": ("cases.raw.schema.json", Draft202012Validator),
    "effective": ("cases.effective.schema.json", Draft202012Validator),
    "taplo": ("cases.taplo.schema.json", Draft4Validator),
}
LOCALE_RE = re.compile(
    r"[A-Za-z]{2,3}(?:[-_](?:[A-Za-z]{4}|[A-Za-z]{2}|[0-9]{3}|"
    r"[A-Za-z0-9]{5,8}|[0-9][A-Za-z0-9]{3}))*\Z"
)
REQUEST_DEFAULTS = {
    "context": True,
    "initialism_mode": "dotted_only",
    "initialism_case": "source",
    "registered_initialism_mode": "expand",
}


@dataclass(frozen=True, slots=True)
class CaseRecord:
    id: str
    source: str
    index: int
    family: str
    maturity: str
    values: Mapping[str, Any]


@dataclass(frozen=True, slots=True)
class ValidationReport:
    records: tuple[CaseRecord, ...]
    errors: tuple[str, ...]
    gaps: tuple[str, ...]
    by_family: Mapping[str, int]
    by_maturity: Mapping[str, int]

    @property
    def case_count(self) -> int:
        return len(self.records)


def _property_path(parts: Sequence[object]) -> str:
    if not parts:
        return "$"
    result = "$"
    for part in parts:
        if isinstance(part, int):
            result += f"[{part}]"
        else:
            result += f".{part}"
    return result


def _schema_refs_are_local(schema: Any, source: str) -> list[str]:
    errors: list[str] = []

    def walk(value: Any, path: str) -> None:
        if isinstance(value, dict):
            reference = value.get("$ref")
            if reference is not None:
                if not isinstance(reference, str) or not reference.startswith("#/"):
                    errors.append(
                        f"{source} {path}.$ref: expected a local JSON pointer, actual {reference!r}"
                    )
                else:
                    target = schema
                    for segment in reference[2:].split("/"):
                        segment = segment.replace("~1", "/").replace("~0", "~")
                        if isinstance(target, dict) and segment in target:
                            target = target[segment]
                        elif (
                            isinstance(target, list)
                            and segment.isdigit()
                            and int(segment) < len(target)
                        ):
                            target = target[int(segment)]
                        else:
                            errors.append(
                                f"{source} {path}.$ref: expected a resolvable local pointer, "
                                f"actual {reference!r}"
                            )
                            break
            for key, child in value.items():
                walk(child, f"{path}.{key}")
        elif isinstance(value, list):
            for index, child in enumerate(value):
                walk(child, f"{path}[{index}]")

    walk(schema, "$")
    return errors


def _schema_errors(validator: Any, schema: dict[str, Any], value: Any, source: str) -> list[str]:
    errors: list[str] = []
    try:
        problems = validator(schema).iter_errors(value)
        for problem in sorted(
            problems,
            key=lambda item: (_property_path(item.absolute_path), item.message),
        ):
            errors.append(
                f"{source} {_property_path(problem.absolute_path)}: expected "
                f"{problem.validator}={problem.validator_value!r}; actual "
                f"{problem.instance!r} ({problem.message})"
            )
    except Exception as exc:
        errors.append(f"{source}: schema validation failed: {type(exc).__name__}: {exc}")
    return errors


def _read_toml(path: Path) -> dict[str, Any]:
    with path.open("rb") as stream:
        value = tomllib.load(stream)
    if not isinstance(value, dict):
        raise ValueError("TOML root must be a table")
    return value


def _family(locale: str, aliases: Mapping[str, str]) -> str:
    primary = locale.replace("_", "-").split("-", 1)[0].lower()
    return aliases.get(primary, primary)


def _safe_case_path(value: str, family: str, root: Path) -> tuple[Path | None, str | None]:
    if not isinstance(value, str) or not value:
        return None, f"expected a nonempty relative POSIX path, actual {value!r}"
    if "\\" in value or PureWindowsPath(value).is_absolute() or PureWindowsPath(value).drive:
        return None, f"expected a relative POSIX path, actual {value!r}"
    if any(part in {"", ".", ".."} for part in value.split("/")):
        return None, f"expected a normalized path without traversal, actual {value!r}"
    path = PurePosixPath(value)
    if path.is_absolute() or len(path.parts) != 3 or path.parts[0] != "cases":
        return None, f"expected cases/{family}/<file>.toml, actual {value!r}"
    if path.parts[1] != family:
        return None, f"expected family-owned path cases/{family}/..., actual {value!r}"
    if path.suffix != ".toml":
        return None, f"expected a .toml case path, actual {value!r}"
    candidate = root / "conformance" / Path(*path.parts)
    current = root / "conformance"
    for part in path.parts:
        current = current / part
        if current.is_symlink():
            return None, f"symlink is not allowed in {value!r}"
    try:
        candidate.resolve().relative_to((root / "conformance").resolve())
    except (OSError, RuntimeError, ValueError):
        return None, f"expected a path contained in the corpus, actual {value!r}"
    return candidate, None


def _load_schemas(schema_dir: Path, errors: list[str]) -> dict[str, tuple[Any, dict[str, Any]]]:
    schemas: dict[str, tuple[Any, dict[str, Any]]] = {}
    for name, (filename, validator) in SCHEMA_FILES.items():
        path = schema_dir / filename
        source = path.relative_to(schema_dir.parent.parent).as_posix()
        try:
            with path.open(encoding="utf-8") as stream:
                schema = json.load(stream)
            if not isinstance(schema, dict):
                raise ValueError("schema root must be an object")
            validator.check_schema(schema)
            validator.check_schema(schema)
            reference_errors = _schema_refs_are_local(schema, source)
            errors.extend(reference_errors)
            if reference_errors:
                continue
            schemas[name] = (validator, schema)
        except (OSError, UnicodeError, json.JSONDecodeError, SchemaError, ValueError) as exc:
            errors.append(f"{source}: invalid schema: {type(exc).__name__}: {exc}")
    return schemas


def validate_corpus(root: Path = ROOT) -> ValidationReport:
    """Validate all declared files and obligations without importing the runtime."""
    root = root.resolve()
    conformance = root / "conformance"
    errors: list[str] = []
    gaps: list[str] = []
    if not root.is_dir() or not conformance.is_dir():
        return ValidationReport((), (f"corpus root is missing: {conformance}",), (), {}, {})

    schemas = _load_schemas(conformance / "schemas", errors)
    manifest_path = conformance / "manifest.toml"
    try:
        manifest = _read_toml(manifest_path)
    except (OSError, UnicodeError, tomllib.TOMLDecodeError, ValueError) as exc:
        return ValidationReport(
            (),
            tuple(sorted(errors + [f"conformance/manifest.toml: {type(exc).__name__}: {exc}"])),
            (),
            {},
            {},
        )

    manifest_schema = schemas.get("manifest")
    if manifest_schema:
        errors.extend(_schema_errors(*manifest_schema, manifest, "conformance/manifest.toml"))
    if type(manifest.get("schema_version")) is not int or manifest.get("schema_version") != 1:
        errors.append(
            f"conformance/manifest.toml schema_version: expected 1, actual {manifest.get('schema_version')!r}"
        )
    if type(manifest.get("case_version")) is not int or manifest.get("case_version") != 1:
        errors.append(
            f"conformance/manifest.toml case_version: expected 1, actual {manifest.get('case_version')!r}"
        )
    locales = manifest.get("locales")
    aliases = manifest.get("locale_aliases")
    if not isinstance(locales, dict) or not isinstance(aliases, dict):
        errors.append("conformance/manifest.toml: expected locale and alias tables")
        return ValidationReport((), tuple(sorted(set(errors))), (), {}, {})

    for alias, family in sorted(aliases.items()):
        if not isinstance(alias, str) or not isinstance(family, str):
            errors.append(
                f"conformance/manifest.toml locale_aliases.{alias}: expected string alias target, actual {family!r}"
            )
            continue
        if family not in locales:
            errors.append(
                f"conformance/manifest.toml locale_aliases.{alias}: expected a declared family, actual {family!r}"
            )
        if alias in locales:
            errors.append(
                f"conformance/manifest.toml locale_aliases.{alias}: alias duplicates a family"
            )

    cases_root = conformance / "cases"
    if not cases_root.is_dir() or cases_root.is_symlink():
        errors.append("conformance/cases: expected a non-symlink directory")
        return ValidationReport((), tuple(sorted(set(errors))), (), {}, {})

    declared_paths: dict[str, str] = {}
    file_paths: dict[str, tuple[str, Path, str]] = {}
    for family, config in sorted(locales.items()):
        if not isinstance(config, dict):
            errors.append(f"conformance/manifest.toml locales.{family}: expected a table")
            continue
        maturity = config.get("maturity")
        if not isinstance(maturity, str) or maturity not in {"stable", "development", "planned"}:
            continue
        required_files = config.get("required_files", [])
        optional_files = config.get("optional_files", [])
        required_ids = config.get("required_ids", [])
        if not all(
            isinstance(items, list) for items in (required_files, optional_files, required_ids)
        ):
            continue
        for kind, entries in (("required", required_files), ("optional", optional_files)):
            for value in entries:
                source = f"conformance/manifest.toml locales.{family}.{kind}_files"
                if not isinstance(value, str):
                    errors.append(f"{source}: expected string path, actual {value!r}")
                    continue
                if value in declared_paths:
                    errors.append(
                        f"{source}: duplicate or cross-family file ownership for {value!r} "
                        f"(already declared by {declared_paths[value]})"
                    )
                    continue
                declared_paths[value] = family
                path, problem = _safe_case_path(value, family, root)
                if problem:
                    errors.append(f"{source}: {problem}")
                    continue
                assert path is not None

                file_paths[value] = (kind, path, maturity)
                if not path.is_file():
                    if kind == "required":
                        message = f"missing required file: {value}"
                        (errors if maturity == "stable" else gaps).append(message)
                    continue

    discovered: set[str] = set()
    for path in sorted(cases_root.rglob("*")):
        relative = path.relative_to(conformance).as_posix()
        if path.is_symlink():
            errors.append(f"{relative}: expected a non-symlink corpus path")
        elif path.is_dir():
            if path.parent == cases_root and path.name not in locales:
                errors.append(f"{relative}: unknown locale directory")
        elif path.is_file():
            if path.suffix != ".toml":
                errors.append(f"{relative}: expected a listed TOML file, actual non-TOML file")
            else:
                discovered.add(relative)
                if relative not in declared_paths:
                    errors.append(f"{relative}: unlisted corpus file")
    for family in sorted(locales):
        directory = cases_root / family
        if directory.exists() and directory.is_dir() and directory.is_symlink():
            errors.append(f"cases/{family}: symlink is not allowed")
        elif directory.exists() and not directory.is_dir():
            errors.append(f"cases/{family}: expected a directory")

    raw_schema = schemas.get("raw")
    effective_schema = schemas.get("effective")
    records: list[CaseRecord] = []
    ids: dict[str, tuple[str, str]] = {}
    found_ids: dict[str, str] = {}
    requests: dict[tuple[Any, ...], tuple[tuple[str, ...], Any, str]] = {}

    for relative, (_kind, path, maturity) in sorted(file_paths.items()):
        if not path.is_file():
            continue
        family = declared_paths[relative]
        try:
            raw = _read_toml(path)
        except (OSError, UnicodeError, tomllib.TOMLDecodeError, ValueError) as exc:
            errors.append(f"{relative}: {type(exc).__name__}: {exc}")
            continue
        if raw_schema:
            errors.extend(_schema_errors(*raw_schema, raw, relative))
        defaults = raw.get("defaults", {})
        tests = raw.get("test", [])
        if not isinstance(defaults, dict) or not isinstance(tests, list):
            continue
        for index, test in enumerate(tests, start=1):
            location = f"{relative} [index {index}]"
            if not isinstance(test, dict):
                continue
            case_id = test.get("id")
            if isinstance(case_id, str):
                location = f"{relative} [{case_id}]"
                previous = ids.get(case_id)
                if previous is not None:
                    errors.append(
                        f"{location} id: expected globally unique ID, actual {case_id!r}; "
                        f"first declared at {previous[1]}"
                    )
                else:
                    ids[case_id] = (family, location)
                    found_ids[case_id] = family
            effective = dict(defaults)
            effective.update(test)
            effective_errors = (
                _schema_errors(*effective_schema, effective, location) if effective_schema else []
            )
            errors.extend(effective_errors)
            locale = effective.get("locale")
            if isinstance(locale, str) and LOCALE_RE.fullmatch(locale):
                actual_family = _family(locale, aliases)
                if actual_family != family:
                    errors.append(
                        f"{location} locale: expected family {family!r}, actual {locale!r} belongs to {actual_family!r}"
                    )
            elif "locale" in effective:
                errors.append(
                    f"{location} locale: expected portable locale syntax, actual {locale!r}"
                )

            if not effective_errors and isinstance(case_id, str) and isinstance(locale, str):
                canonical = dict(REQUEST_DEFAULTS)
                canonical.update(
                    {
                        "operation": effective.get("operation"),
                        "locale": locale,
                        "input": effective.get("input"),
                    }
                )
                for option in REQUEST_DEFAULTS:
                    if option in effective:
                        canonical[option] = effective[option]
                key = tuple((name, canonical[name]) for name in sorted(canonical))
                outputs = effective.get("outputs")
                if isinstance(outputs, list) and all(isinstance(item, str) for item in outputs):
                    expectation = tuple(sorted(outputs))
                    note = effective.get("note")
                    previous = requests.get(key)
                    if previous is None:
                        requests[key] = (expectation, note, location)
                    else:
                        old_outputs, old_note, old_location = previous
                        if old_outputs != expectation:
                            errors.append(
                                f"{location} outputs: expected the same output set as {old_location}, "
                                f"actual {expectation!r} conflicts with {old_outputs!r}"
                            )
                        elif not (
                            isinstance(note, str)
                            and note.startswith("migration-duplicate:")
                            and note == old_note
                        ):
                            errors.append(
                                f"{location}: expected a shared migration-duplicate: note for "
                                f"identical request at {old_location}, actual {note!r}"
                            )
            if not effective_errors and isinstance(case_id, str):
                records.append(CaseRecord(case_id, relative, index, family, maturity, effective))

    for family, config in sorted(locales.items()):
        if (
            not isinstance(config, dict)
            or not isinstance(config.get("maturity"), str)
            or config.get("maturity")
            not in {
                "stable",
                "development",
                "planned",
            }
        ):
            continue
        maturity = config["maturity"]
        required_ids = config.get("required_ids", [])
        if not isinstance(required_ids, list):
            continue
        for case_id in required_ids:
            if not isinstance(case_id, str):
                continue
            actual_family = found_ids.get(case_id)
            if actual_family is None:
                message = f"locales.{family}: missing required test ID {case_id!r}"
                (errors if maturity == "stable" else gaps).append(message)
            elif actual_family != family:
                errors.append(
                    f"locales.{family} required ID {case_id!r}: expected family {family!r}, "
                    f"actual family {actual_family!r}"
                )

    by_family = Counter(record.family for record in records)
    by_maturity = Counter(record.maturity for record in records)
    family_counts = {family: by_family.get(family, 0) for family in sorted(locales)}
    maturity_counts = {
        maturity: by_maturity.get(maturity, 0) for maturity in ("stable", "development", "planned")
    }
    return ValidationReport(
        tuple(records),
        tuple(sorted(set(errors))),
        tuple(sorted(set(gaps))),
        family_counts,
        maturity_counts,
    )


def _filter_family(
    value: str, locales: Mapping[str, Any], aliases: Mapping[str, str]
) -> str | None:
    normalized = value.casefold()
    if normalized in locales:
        return normalized
    return aliases.get(normalized)


def select_records(
    records: Sequence[CaseRecord],
    locales: Mapping[str, Any],
    aliases: Mapping[str, str],
    selected_locales: Sequence[str] | None = None,
    *,
    include_development: bool = False,
    include_all: bool = False,
) -> tuple[CaseRecord, ...]:
    """Select after full validation, using family or exact requested locale."""
    if selected_locales is not None and not selected_locales:
        raise ValueError("locale selection must not be empty")
    if include_all:
        allowed = {"stable", "development", "planned"}
    elif include_development:
        allowed = {"stable", "development"}
    else:
        allowed = {"stable"}
    candidates = [record for record in records if record.maturity in allowed]
    if selected_locales is None:
        selected = candidates
    else:
        normalized_exact = {
            value.casefold().replace("_", "-")
            for value in selected_locales
            if isinstance(value, str)
        }
        families: set[str] = set()
        for value in selected_locales:
            if not isinstance(value, str) or not value or not LOCALE_RE.fullmatch(value):
                raise ValueError(f"invalid locale selection {value!r}")
            family = _filter_family(value, locales, aliases)
            if family is not None and "-" not in value and "_" not in value:
                families.add(family)
                continue
            if not any(
                record.values.get("locale", "").casefold().replace("_", "-")
                == value.casefold().replace("_", "-")
                for record in records
            ):
                raise ValueError(f"unknown locale selection {value!r}")
        selected = [
            record
            for record in candidates
            if record.family in families
            or record.values.get("locale", "").casefold().replace("_", "-") in normalized_exact
        ]
    if not selected:
        selection = ", ".join(selected_locales or ()) or "stable corpus"
        raise ValueError(f"no executable conformance cases selected for {selection}")
    return tuple(selected)


def _load_manifest(root: Path) -> dict[str, Any]:
    with (root / "conformance" / "manifest.toml").open("rb") as stream:
        return tomllib.load(stream)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--locale", action="append", dest="locales")
    parser.add_argument("--json", action="store_true", help="write deterministic JSON report")
    args = parser.parse_args(argv)

    report = validate_corpus(args.root)
    selected_count = report.case_count
    errors = list(report.errors)
    if not errors:
        try:
            manifest = _load_manifest(args.root.resolve())
            selected_count = len(
                select_records(
                    report.records,
                    manifest["locales"],
                    manifest["locale_aliases"],
                    args.locales,
                )
            )
        except (
            OSError,
            UnicodeError,
            tomllib.TOMLDecodeError,
            KeyError,
            TypeError,
            ValueError,
        ) as exc:
            errors.append(f"selection: {type(exc).__name__}: {exc}")

    result = {
        "by_family": dict(report.by_family),
        "by_maturity": dict(report.by_maturity),
        "case_count": report.case_count,
        "errors": sorted(set(errors)),
        "gaps": list(report.gaps),
        "selected_count": selected_count if not errors else 0,
    }
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True))
    else:
        for gap in report.gaps:
            print(f"GAP: {gap}")
        for error in result["errors"]:
            print(f"ERROR: {error}", file=sys.stderr)
        if not errors:
            print(
                f"Validated {report.case_count} cases; selected {selected_count}; "
                f"by maturity {dict(report.by_maturity)}"
            )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
