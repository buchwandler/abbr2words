"""Load execution-ready cases after validating the complete corpus."""

from __future__ import annotations

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib  # type: ignore[no-redef]

from collections.abc import Sequence
from pathlib import Path

from .validate import ROOT, CaseRecord, select_records, validate_corpus


class CorpusValidationError(ValueError):
    """Raised when execution is attempted with an invalid corpus or selection."""


def load_records(
    root: Path = ROOT,
    *,
    locales: Sequence[str] | None = None,
    include_development: bool = False,
    include_all: bool = False,
) -> tuple[CaseRecord, ...]:
    """Validate the entire corpus, then select executable records."""
    report = validate_corpus(root)
    if report.errors:
        raise CorpusValidationError("\n".join(report.errors))
    try:
        with (root / "conformance" / "manifest.toml").open("rb") as stream:
            manifest = tomllib.load(stream)
    except (OSError, UnicodeError, tomllib.TOMLDecodeError) as exc:
        raise CorpusValidationError(f"cannot read conformance manifest: {exc}") from exc
    try:
        return select_records(
            report.records,
            manifest["locales"],
            manifest["locale_aliases"],
            locales,
            include_development=include_development,
            include_all=include_all,
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise CorpusValidationError(str(exc)) from exc
