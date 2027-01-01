from __future__ import annotations

from pathlib import Path

import pytest

from conformance.tooling.loader import CorpusValidationError, load_records
from conformance.tooling.validate import CaseRecord

ROOT = Path(__file__).resolve().parents[1]
RECORDS_KEY = pytest.StashKey[tuple[CaseRecord, ...]]()


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("conformance", "portable linguistic conformance corpus")
    group.addoption(
        "--conformance-development",
        action="store_true",
        default=False,
        help="include development-maturity conformance cases",
    )
    group.addoption(
        "--conformance-all",
        action="store_true",
        default=False,
        help="include all conformance maturities, including planned cases",
    )
    group.addoption(
        "--conformance-locale",
        action="append",
        default=None,
        metavar="LOCALE",
        help="select a locale family or exact requested locale (repeatable)",
    )


def _records(config: pytest.Config) -> tuple[CaseRecord, ...]:
    try:
        return config.stash[RECORDS_KEY]
    except KeyError:
        pass
    try:
        records = load_records(
            ROOT,
            locales=config.getoption("conformance_locale"),
            include_development=config.getoption("conformance_development"),
            include_all=config.getoption("conformance_all"),
        )
    except CorpusValidationError as exc:
        raise pytest.UsageError(f"conformance collection failed: {exc}") from exc
    config.stash[RECORDS_KEY] = records
    return records


def pytest_generate_tests(metafunc: pytest.Metafunc) -> None:
    if "conformance_case" in metafunc.fixturenames:
        records = _records(metafunc.config)
        metafunc.parametrize("conformance_case", records, ids=[record.id for record in records])


@pytest.fixture
def conformance_records(request: pytest.FixtureRequest) -> tuple[CaseRecord, ...]:
    return _records(request.config)
