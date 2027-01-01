from __future__ import annotations

import csv
from pathlib import Path

from scripts.check_conformance_literals import find_unledgered_literals


def test_guard_allows_retained_ledger_rows_and_reports_new_output_literals(tmp_path: Path) -> None:
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_sample.py").write_text(
        "def test_retained():\n"
        '    assert abbr2words("input", lang="en") == "old output"\n'
        "\n"
        "def test_new_function_call():\n"
        '    assert abbr2words("new", lang="en") == "new output"\n'
        "\n"
        "def test_new_method_call():\n"
        '    assert expander.expand("local") == "local output"\n',
        encoding="utf-8",
    )

    ledger = tmp_path / "conformance" / "migrations" / "phase-2-ledger.csv"
    ledger.parent.mkdir(parents=True)
    with ledger.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=("source", "function", "assertion", "disposition"),
        )
        writer.writeheader()
        writer.writerow(
            {
                "source": "tests/test_sample.py",
                "function": "test_retained",
                "assertion": "L2: abbr2words('input', lang='en') == 'old output'",
                "disposition": "retained",
            }
        )

    assert find_unledgered_literals(tmp_path) == [
        "tests/test_sample.py:5:test_new_function_call: "
        "abbr2words('new', lang='en') == 'new output'",
        "tests/test_sample.py:8:test_new_method_call: expander.expand('local') == 'local output'",
    ]
