from __future__ import annotations

import ast
import contextlib
import csv
import hashlib
import io
import itertools
import json
import re
import sys
from pathlib import Path
from typing import Any

import pytest

from conformance.tooling.validate import REQUEST_DEFAULTS, validate_corpus

ROOT = Path(__file__).resolve().parents[1]
FIELDS = (
    "source",
    "function",
    "parameter_row",
    "assertion",
    "effective_request",
    "expected_result",
    "target",
    "disposition",
    "rationale",
    "verification",
)


class Substitute(ast.NodeTransformer):
    def __init__(self, values: dict[str, Any]) -> None:
        self.values = values

    def visit_Name(self, node: ast.Name) -> ast.expr:
        if node.id in self.values:
            return ast.copy_location(ast.Constant(self.values[node.id]), node)
        return node


def static_value(node: ast.expr, values: dict[str, Any]) -> Any:
    replaced = Substitute(values).visit(
        ast.fix_missing_locations(ast.parse(ast.unparse(node), mode="eval").body)
    )
    if isinstance(replaced, ast.IfExp):
        try:
            if isinstance(replaced.test, ast.Compare) and len(replaced.test.ops) == 1:
                left = static_value(replaced.test.left, {})
                right = static_value(replaced.test.comparators[0], {})
                operator = replaced.test.ops[0]
                if isinstance(operator, ast.In):
                    condition = left in right
                elif isinstance(operator, ast.NotIn):
                    condition = left not in right
                elif isinstance(operator, ast.Eq):
                    condition = left == right
                elif isinstance(operator, ast.NotEq):
                    condition = left != right
                else:
                    return None
            else:
                condition = static_value(replaced.test, {})
            return static_value(replaced.body if condition else replaced.orelse, {})
        except (TypeError, ValueError):
            return None
    if isinstance(replaced, ast.JoinedStr):
        parts: list[str] = []
        for part in replaced.values:
            if isinstance(part, ast.Constant) and isinstance(part.value, str):
                parts.append(part.value)
            elif isinstance(part, ast.FormattedValue):
                value = static_value(part.value, {})
                spec = static_value(part.format_spec, {}) if part.format_spec is not None else ""
                if value is None or not isinstance(spec, str):
                    return None
                if part.conversion == ord("r"):
                    value = repr(value)
                elif part.conversion == ord("s"):
                    value = str(value)
                elif part.conversion == ord("a"):
                    value = ascii(value)
                parts.append(format(value, spec))
            else:
                return None
        return "".join(parts)
    if isinstance(replaced, ast.BinOp) and isinstance(replaced.op, ast.Add):
        left = static_value(replaced.left, {})
        right = static_value(replaced.right, {})
        if isinstance(left, type(right)) and isinstance(left, (str, tuple, list)):
            return left + right
        return None
    if isinstance(replaced, ast.Call) and isinstance(replaced.func, ast.Attribute):
        receiver = static_value(replaced.func.value, {})
        args = [static_value(argument, {}) for argument in replaced.args]
        if replaced.func.attr == "join" and isinstance(receiver, str) and len(args) == 1:
            if isinstance(args[0], (str, tuple, list)) and all(
                isinstance(item, str) for item in args[0]
            ):
                return receiver.join(args[0])
        if replaced.func.attr == "replace" and isinstance(receiver, str) and len(args) in {2, 3}:
            if all(isinstance(item, str) for item in args[:2]):
                return receiver.replace(*args)
        return None
    try:
        return ast.literal_eval(replaced)
    except (ValueError, TypeError, SyntaxError):
        return None


def parameter_rows(
    function: ast.FunctionDef, module_values: dict[str, Any]
) -> tuple[list[dict[str, Any]], bool]:
    rows: list[dict[str, Any]] = [{}]
    unresolved = False
    for decorator in function.decorator_list:
        if not (
            isinstance(decorator, ast.Call)
            and ast.unparse(decorator.func).endswith("parametrize")
            and len(decorator.args) >= 2
        ):
            continue
        names = static_value(decorator.args[0], module_values)
        values = static_value(decorator.args[1], module_values)
        if isinstance(names, str):
            names = [name.strip() for name in names.split(",")]
        if not isinstance(names, (list, tuple)) or not isinstance(values, (list, tuple)):
            unresolved = True
            continue
        options: list[dict[str, Any]] = []
        for value in values:
            items = value if isinstance(value, tuple) else (value,)
            if len(items) == len(names):
                options.append(dict(zip(names, items, strict=True)))
        rows = [left | right for left, right in itertools.product(rows, options)]
    return rows, unresolved


def module_constants(tree: ast.Module) -> dict[str, Any]:
    values: dict[str, Any] = {}
    for node in tree.body:
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
        ):
            value = static_value(node.value, values)
            if value is not None:
                values[node.targets[0].id] = value
    return values


def constant_assignments(
    function: ast.FunctionDef, initial: dict[str, Any] | None = None
) -> dict[str, Any]:
    values = dict(initial or {})
    for node in function.body:
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
        ):
            value = static_value(node.value, values)
            if value is not None:
                values[node.targets[0].id] = value
        elif (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.value is not None
        ):
            value = static_value(node.value, values)
            if value is not None:
                values[node.target.id] = value
    return values


def bind_target(target: ast.expr, value: Any) -> dict[str, Any] | None:
    if isinstance(target, ast.Name):
        return {target.id: value}
    if isinstance(target, (ast.Tuple, ast.List)) and isinstance(value, (tuple, list)):
        if len(target.elts) == len(value):
            bound: dict[str, Any] = {}
            for name, item in zip(target.elts, value, strict=True):
                values = bind_target(name, item)
                if values is None:
                    return None
                bound.update(values)
            return bound
    return None


def loop_rows(
    function: ast.FunctionDef, assertion: ast.Assert, initial: dict[str, Any]
) -> tuple[list[dict[str, Any]], bool]:
    parents = {
        child: parent for parent in ast.walk(function) for child in ast.iter_child_nodes(parent)
    }
    node: ast.AST = assertion
    loops: list[ast.For | ast.AsyncFor] = []
    while node in parents:
        node = parents[node]
        if isinstance(node, (ast.For, ast.AsyncFor)):
            loops.append(node)
    rows = [initial]
    for loop in reversed(loops):
        expanded: list[dict[str, Any]] = []
        for row in rows:
            values = static_value(loop.iter, row)
            if not isinstance(values, (tuple, list)):
                return rows, True
            for value in values:
                bindings = bind_target(loop.target, value)
                if bindings is None:
                    return rows, True
                expanded.append(row | bindings)
        rows = expanded
    return rows, False


def call_name(node: ast.Call) -> str:
    return ast.unparse(node.func)


def custom_entry_mutation(function: ast.FunctionDef) -> bool:
    mutation_names = {"add_abbreviation", "add_custom_abbreviation", "set_unit", "remove_unit"}
    for node in ast.walk(function):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr in mutation_names or node.func.attr == "add":
                return True
    return False


def public_expand_call(
    node: ast.Call, values: dict[str, Any]
) -> tuple[str | None, str | None, dict[str, Any]]:
    name = call_name(node)
    locale: Any = None
    if name == "abbr2words":
        for keyword in node.keywords:
            if keyword.arg == "lang":
                locale = static_value(keyword.value, values)
    elif name.startswith(("get_shared_expander(", "get_expander(")) and name.endswith(".expand"):
        try:
            getter = ast.parse(name.removesuffix(".expand"), mode="eval").body
            if isinstance(getter, ast.Call) and getter.args:
                locale = static_value(getter.args[0], values)
        except SyntaxError:
            pass
    else:
        return None, None, {}

    source = static_value(node.args[0], values) if node.args else None
    options: dict[str, Any] = {}
    for keyword in node.keywords:
        if keyword.arg is not None:
            options[keyword.arg] = static_value(keyword.value, values)
    return locale, source, options


def case_family(locale: str, aliases: dict[str, str]) -> str:
    primary = locale.replace("_", "-").split("-", 1)[0].lower()
    return aliases.get(primary, primary)


def display_values(values: dict[str, Any]) -> str:
    try:
        return json.dumps(values, ensure_ascii=False, sort_keys=True)
    except TypeError:
        return repr(values)


def row_for_assertion(
    source: str,
    function: ast.FunctionDef,
    assertion: ast.Assert,
    values: dict[str, Any],
    row_label: str,
    row_number: int,
    row_unresolved: bool,
    requests: dict[tuple[Any, ...], tuple[list[str], str]],
    aliases: dict[str, str],
) -> dict[str, str]:
    expression = ast.unparse(assertion.test)
    call: ast.Call | None = None
    expected: Any = None
    if (
        isinstance(assertion.test, ast.Compare)
        and len(assertion.test.ops) == 1
        and isinstance(assertion.test.ops[0], ast.Eq)
        and len(assertion.test.comparators) == 1
    ):
        left, right = assertion.test.left, assertion.test.comparators[0]
        if isinstance(left, ast.Call):
            candidate = static_value(right, values)
            if isinstance(candidate, str):
                call, expected = left, candidate
        if call is None and isinstance(right, ast.Call):
            candidate = static_value(left, values)
            if isinstance(candidate, str):
                call, expected = right, candidate

    if call is None:
        candidate_call = None
        if (
            isinstance(assertion.test, ast.Compare)
            and len(assertion.test.ops) == 1
            and isinstance(assertion.test.ops[0], ast.Eq)
            and len(assertion.test.comparators) == 1
        ):
            if isinstance(assertion.test.left, ast.Call):
                candidate_call = assertion.test.left
            elif isinstance(assertion.test.comparators[0], ast.Call):
                candidate_call = assertion.test.comparators[0]
        if candidate_call is not None:
            candidate_name = call_name(candidate_call)
            if candidate_name == "abbr2words" or (
                candidate_name.startswith(("get_shared_expander(", "get_expander("))
                and candidate_name.endswith(".expand")
            ):
                dynamic_contracts = {
                    "test_every_released_base_instantiates_and_validates",
                    "test_current_master_only_base_is_conservative_and_unicode_safe",
                    "test_foundation_base_is_registered_and_fails_closed",
                    "test_every_reviewed_unit_requires_numeric_context",
                    "test_ar_unit_labels",
                    "test_conservative_mode_is_idempotent_for_accepted_tokens",
                    "test_initialism_processing_is_idempotent",
                    "test_idempotence_on_a_deterministic_unicode_matrix",
                    "test_japanese_language_aliases",
                    "test_korean_language_aliases",
                    "test_every_released_locale_inherits_and_validates",
                    "test_public_replacement_result_is_immutable_and_reconstructible",
                }
                is_retained = function.name in dynamic_contracts
                return {
                    "source": source,
                    "function": function.name,
                    "parameter_row": row_label,
                    "assertion": f"L{assertion.lineno}: {expression}",
                    "effective_request": "",
                    "expected_result": "",
                    "target": "",
                    "disposition": "retained" if is_retained else "blocked",
                    "rationale": (
                        "Dynamic registry-derived, alias parity, or idempotence behavior remains a Python contract."
                        if is_retained
                        else "Exact public output assertion has unresolved dynamic input or expectation; review manually."
                    ),
                    "verification": (
                        "Retained in the Python test suite."
                        if is_retained
                        else "Resolve the source row and effective request before disposition."
                    ),
                }
        return {
            "source": source,
            "function": function.name,
            "parameter_row": row_label,
            "assertion": f"L{assertion.lineno}: {expression}",
            "effective_request": "",
            "expected_result": "",
            "target": "",
            "disposition": "retained",
            "rationale": "Non-output, structural, dynamic, partial, or Python-specific assertion.",
            "verification": "Source function reviewed; retain Python contract.",
        }
    name = call_name(call)
    if name != "abbr2words" and not (
        name.startswith(("get_shared_expander(", "get_expander(")) and name.endswith(".expand")
    ):
        return {
            "source": source,
            "function": function.name,
            "parameter_row": row_label,
            "assertion": f"L{assertion.lineno}: {expression}",
            "effective_request": "",
            "expected_result": json.dumps(expected, ensure_ascii=False),
            "target": "",
            "disposition": "retained",
            "rationale": "Assertion is not a portable expansion call; retain its Python API contract.",
            "verification": "Retained in the Python test suite.",
        }
    if function.name in {
        "test_every_released_base_instantiates_and_validates",
        "test_current_master_only_base_is_conservative_and_unicode_safe",
        "test_foundation_base_is_registered_and_fails_closed",
        "test_ar_unit_labels",
        "test_every_reviewed_unit_requires_numeric_context",
    }:
        return {
            "source": source,
            "function": function.name,
            "parameter_row": row_label,
            "assertion": f"L{assertion.lineno}: {expression}",
            "effective_request": "",
            "expected_result": json.dumps(expected, ensure_ascii=False),
            "target": "",
            "disposition": "retained",
            "rationale": "Depends on a dynamic registry-derived locale or unit matrix; preserve the Python inventory contract.",
            "verification": "Retained in the Python test suite.",
        }

    if custom_entry_mutation(function):
        return {
            "source": source,
            "function": function.name,
            "parameter_row": row_label,
            "assertion": f"L{assertion.lineno}: {expression}",
            "effective_request": "",
            "expected_result": json.dumps(expected, ensure_ascii=False),
            "target": "",
            "disposition": "retained",
            "rationale": "Depends on user-defined entry mutation; preserve the Python customization contract.",
            "verification": "Retained in the Python test suite.",
        }

    locale, input_text, options = public_expand_call(call, values)
    if locale is None and "lang" not in options:
        return {
            "source": source,
            "function": function.name,
            "parameter_row": row_label,
            "assertion": f"L{assertion.lineno}: {expression}",
            "effective_request": "",
            "expected_result": json.dumps(expected, ensure_ascii=False),
            "target": "",
            "disposition": "retained",
            "rationale": "Depends on the public API locale default; preserve that Python default contract.",
            "verification": "Retained in the Python test suite.",
        }
    allowed = {"lang", *REQUEST_DEFAULTS}
    unexpected = sorted(set(options) - allowed)
    if unexpected:
        return {
            "source": source,
            "function": function.name,
            "parameter_row": row_label,
            "assertion": f"L{assertion.lineno}: {expression}",
            "effective_request": "",
            "expected_result": json.dumps(expected, ensure_ascii=False),
            "target": "",
            "disposition": "retained",
            "rationale": f"Uses Python-only or unsupported option(s): {', '.join(unexpected)}.",
            "verification": "Retained in the Python test suite.",
        }
    if not isinstance(locale, str) or not isinstance(input_text, str) or row_unresolved:
        return {
            "source": source,
            "function": function.name,
            "parameter_row": row_label,
            "assertion": f"L{assertion.lineno}: {expression}",
            "effective_request": "",
            "expected_result": json.dumps(expected, ensure_ascii=False),
            "target": "",
            "disposition": "blocked",
            "rationale": "Exact public output assertion needs manual row/request resolution before disposition.",
            "verification": "Review the source call and effective request manually.",
        }
    explicit_options = {key: value for key, value in options.items() if key != "lang"}
    request = {
        "operation": "expand",
        "locale": locale,
        "input": input_text,
        **REQUEST_DEFAULTS,
        **explicit_options,
    }
    key = tuple((name, request[name]) for name in sorted(request))
    existing = requests.get(key)
    family = case_family(locale, aliases)
    if function.name in {
        "test_context_mode_is_respected_independent_of_call_order",
        "test_chinese_mainland_language_aliases",
    }:
        target = existing[1] if existing is not None else ""
        disposition = "retained"
        rationale = (
            "Preserve the Python call-order and shared-expander state contract."
            if function.name == "test_context_mode_is_respected_independent_of_call_order"
            else "Preserve the Python locale-alias expansion contract."
        )
        verification = "Retained in the Python test suite."
    elif existing is not None:
        outputs, case_id = existing
        disposition = "duplicate" if expected in outputs else "blocked"
        rationale = (
            "Equivalent effective request and expectation already exist in the corpus."
            if disposition == "duplicate"
            else f"Effective request conflicts with existing case {case_id}; investigate, do not union expectations."
        )
        target = case_id
        verification = (
            f"python -m pytest -q tests/test_conformance.py --conformance-locale {family}"
        )
    else:
        stem = re.sub(r"[^a-z0-9]+", "-", function.name.removeprefix("test_").lower()).strip("-")
        digest = hashlib.sha256(
            json.dumps(request, ensure_ascii=False, sort_keys=True).encode()
        ).hexdigest()[:10]
        case_id = f"{family}-phase2-{stem}-{digest}"
        target = f"cases/{family}/phase-2-regressions.toml#{case_id}"
        disposition = "migrate"
        rationale = "Exact deterministic public expansion output has no equivalent effective corpus request."
        verification = "Add reviewed case, run python -m conformance.tooling.validate and its locale pytest selection."
        requests[key] = ([expected], case_id)
    return {
        "source": source,
        "function": function.name,
        "parameter_row": row_label,
        "assertion": f"L{assertion.lineno}: {expression}",
        "effective_request": json.dumps(request, ensure_ascii=False, sort_keys=True),
        "expected_result": json.dumps(expected, ensure_ascii=False),
        "target": target,
        "disposition": disposition,
        "rationale": rationale,
        "verification": verification,
    }


def collection_inventory(
    report: Any,
) -> list[dict[str, str]]:
    class Collector:
        items: list[Any]

        def __init__(self) -> None:
            self.items = []

        def pytest_collection_finish(self, session: Any) -> None:
            self.items = list(session.items)

    collector = Collector()
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        exit_code = pytest.main(["--collect-only", "-q", str(ROOT / "tests")], plugins=[collector])
    if exit_code != pytest.ExitCode.OK:
        raise RuntimeError(f"Pytest collection failed with exit code {exit_code}.")

    expected_case_ids = {case.id for case in report.records if case.maturity == "stable"}
    observed_case_ids: set[str] = set()
    rows: list[dict[str, str]] = []
    for item in collector.items:
        callspec = getattr(item, "callspec", None)
        params = callspec.params if callspec is not None else {}
        case = params.get("conformance_case")
        if case is not None:
            observed_case_ids.add(case.id)
        source = Path(item.path).relative_to(ROOT).as_posix()
        rows.append(
            {
                "source": source,
                "function": getattr(item, "originalname", None) or item.name,
                "parameter_row": callspec.id if callspec is not None else "{}",
                "assertion": f"pytest collection ID: {item.nodeid}",
                "effective_request": "",
                "expected_result": "",
                "target": case.id if case is not None else "",
                "disposition": "retained",
                "rationale": (
                    "Collected conformance case is already represented by its canonical TOML record."
                    if case is not None
                    else "Collection identity preserves parameter products; assertion rows separately classify behavior."
                ),
                "verification": "python -m pytest --collect-only -q",
            }
        )
    if observed_case_ids != expected_case_ids:
        missing = sorted(expected_case_ids - observed_case_ids)
        unexpected = sorted(observed_case_ids - expected_case_ids)
        raise RuntimeError(
            f"Collected stable conformance IDs differ from corpus: missing={missing}, unexpected={unexpected}."
        )
    return rows


def inventory() -> list[dict[str, str]]:
    report = validate_corpus(ROOT)
    if report.errors:
        raise RuntimeError("Corpus validation failed: " + "; ".join(report.errors))
    with (ROOT / "conformance" / "manifest.toml").open("rb") as stream:
        import tomllib

        manifest = tomllib.load(stream)
    aliases = manifest["locale_aliases"]
    requests: dict[tuple[Any, ...], tuple[list[str], str]] = {}
    for case in report.records:
        request = {
            key: case.values.get(key, REQUEST_DEFAULTS.get(key))
            for key in ("operation", "locale", "input", *REQUEST_DEFAULTS)
        }
        key = tuple((name, request[name]) for name in sorted(request))
        requests[key] = (list(case.values["outputs"]), case.id)

    rows: list[dict[str, str]] = []
    test_files = [ROOT / "tests" / "conftest.py", *sorted((ROOT / "tests").glob("test*.py"))]
    for path in test_files:
        source = path.relative_to(ROOT).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"))
        module_values = module_constants(tree)
        functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)]
        for function in functions:
            is_test = function.name.startswith("test_")
            if not is_test:
                rows.append(
                    {
                        "source": source,
                        "function": function.name,
                        "parameter_row": "fixture/helper inventory",
                        "assertion": "function definition",
                        "effective_request": "",
                        "expected_result": "",
                        "target": "",
                        "disposition": "retained",
                        "rationale": "Fixture or helper supports Python-specific test setup and execution.",
                        "verification": f"Reviewed with {source}.",
                    }
                )
            parameter_values, unresolved = (
                parameter_rows(function, module_values) if is_test else ([{}], False)
            )
            assertions = [node for node in ast.walk(function) if isinstance(node, ast.Assert)]
            if is_test and not assertions:
                rows.append(
                    {
                        "source": source,
                        "function": function.name,
                        "parameter_row": "function inventory",
                        "assertion": "no assert statement",
                        "effective_request": "",
                        "expected_result": "",
                        "target": "",
                        "disposition": "retained",
                        "rationale": "Test function has no Python assert statement; preserve its exception or side-effect contract.",
                        "verification": f"python -m pytest -q {source}::{function.name}",
                    }
                )
            for assertion in assertions:
                rows_for_assertion = parameter_values if is_test else [{}]
                for parameter_values_row in rows_for_assertion:
                    initial = module_values | parameter_values_row
                    values = constant_assignments(function, initial)
                    expanded_rows, loop_unresolved = loop_rows(function, assertion, values)
                    for number, row_values in enumerate(expanded_rows, start=1):
                        loop_values = {
                            key: value
                            for key, value in row_values.items()
                            if key not in initial or initial[key] != value
                        }
                        label_values = parameter_values_row | loop_values
                        label = display_values(label_values) if label_values else "{}"
                        row_unresolved = unresolved or loop_unresolved
                        if row_unresolved:
                            label += " [unresolved decorator or loop rows]"
                        rows.append(
                            row_for_assertion(
                                source,
                                function,
                                assertion,
                                row_values,
                                label,
                                number,
                                row_unresolved,
                                requests,
                                aliases,
                            )
                        )
            for loop in ast.walk(function):
                if isinstance(loop, (ast.For, ast.AsyncFor, ast.While)):
                    rows.append(
                        {
                            "source": source,
                            "function": function.name,
                            "parameter_row": "loop inventory",
                            "assertion": f"L{loop.lineno}: {type(loop).__name__}",
                            "effective_request": "",
                            "expected_result": "",
                            "target": "",
                            "disposition": "retained",
                            "rationale": "Loop control remains Python; literal assertions in its body are inventoried separately.",
                            "verification": f"Reviewed with {source}::{function.name}.",
                        }
                    )
    rows.extend(collection_inventory(report))

    for path in sorted((ROOT / "tests" / "data").rglob("*")):
        if not path.is_file():
            continue
        source = path.relative_to(ROOT).as_posix()
        rows.append(
            {
                "source": source,
                "function": "external data inventory",
                "parameter_row": "file",
                "assertion": "external fixture, snapshot, or benchmark data",
                "effective_request": "",
                "expected_result": "",
                "target": "",
                "disposition": "retained",
                "rationale": "Keep upstream fixture and registry/benchmark data separate from normative conformance vectors.",
                "verification": "Review consumers, provenance, licensing, and source-distribution inclusion.",
            }
        )
    return rows


def main() -> int:
    writer = csv.DictWriter(sys.stdout, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(inventory())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
