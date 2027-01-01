"""Guard direct literal output assertions against the retained migration ledger."""

from __future__ import annotations

import ast
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _portable_literal_expression(node: ast.expr) -> str | None:
    if (
        not isinstance(node, ast.Compare)
        or len(node.ops) != 1
        or not isinstance(node.ops[0], ast.Eq)
    ):
        return None

    left, right = node.left, node.comparators[0]

    def is_expansion_call(value: ast.expr) -> bool:
        if not isinstance(value, ast.Call):
            return False
        function = value.func
        return (isinstance(function, ast.Name) and function.id == "abbr2words") or (
            isinstance(function, ast.Attribute) and function.attr == "expand"
        )

    if is_expansion_call(left) and isinstance(right, ast.Constant) and isinstance(right.value, str):
        return ast.unparse(node)
    if is_expansion_call(right) and isinstance(left, ast.Constant) and isinstance(left.value, str):
        return ast.unparse(node)
    return None


def _retained_ledger_entries(ledger_path: Path) -> set[tuple[str, str, str]]:
    entries: set[tuple[str, str, str]] = set()
    with ledger_path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["disposition"] != "retained":
                continue
            prefix, separator, expression = row["assertion"].partition(":")
            if separator and prefix.startswith("L") and prefix[1:].isdigit():
                entries.add((row["source"], row["function"], expression.strip()))
    return entries


def find_unledgered_literals(root: Path = ROOT) -> list[str]:
    allowed = _retained_ledger_entries(root / "conformance" / "migrations" / "phase-2-ledger.csv")
    findings: list[str] = []

    for path in sorted((root / "tests").rglob("test_*.py")):
        relative_path = path.relative_to(root).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=relative_path)

        def visit(
            node: ast.AST, test_function: str | None = None, source_path: str = relative_path
        ) -> None:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                current_test = node.name if node.name.startswith("test_") else test_function
                for child in node.body:
                    visit(child, current_test, source_path)
                return

            if isinstance(node, ast.Assert) and test_function is not None:
                expression = _portable_literal_expression(node.test)
                if (
                    expression is not None
                    and (source_path, test_function, expression) not in allowed
                ):
                    findings.append(f"{source_path}:{node.lineno}:{test_function}: {expression}")

            for child in ast.iter_child_nodes(node):
                visit(child, test_function, source_path)

        visit(tree)

    return findings


def main() -> int:
    findings = find_unledgered_literals()
    if findings:
        print("Unledgered direct literal output assertions:")
        print("\n".join(findings))
        return 1
    print("No unledgered direct literal output assertions found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
