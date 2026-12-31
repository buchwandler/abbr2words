# Portable conformance implementation report v1

## Scope and revisions

Implemented task `task-0053` against Abbr2words checkout `56641ddf11b54e59900d973f962606073d399901`, using Numeralform checkout `656efd50fc7b222120b12b73a995b0ae2388248b` as the architecture reference. Runtime expansion code and runtime dependencies were not changed. The `dev` extra carries validator and test tooling only.

## Corpus and migration results

The manifest describes 62 locale families. Validation found 450 exact output records with no errors or gaps: 319 stable records and 131 optional planned records, with no development records. Stable English contains 218 records and German 101. Planned family counts are Spanish 24, French 15, Italian 12, Dutch 3, Polish 4, Swedish 46, Turkish 6, and Arabic, Japanese, Korean, Russian, Thai, Vietnamese, and Chinese 3 each. Counts are inventory, not linguistic coverage.

All portable rows have stable IDs and source notes. Per-batch migration notes map each ID group to source functions and parameter rows, and case files record effective options. English and German are the stable pilot. Planned cases stay out of default pytest execution. Broader script-specific unit matrices and structural/API contracts remain in Python tests, as listed in `retained-python-tests-v1.md`.

## Validation evidence

| Command | Result |
|---|---|
| `python -m conformance.tooling.validate --json` | 450 records, 319 selected by default, zero errors and zero gaps |
| All-record adapter execution via `validate_corpus()` and `assert_conforms()` | All 450 records passed, including planned samples |
| `python -m pytest --tb=no` | 2302 passed |
| Baseline `python -m pytest --tb=no` at target HEAD in a temporary Git worktree | 1943 passed |
| `python -m ruff check .` | Passed |
| `python -m ruff format --check .` | 232 files already formatted |
| `python -m mypy abbr2words examples` | Passed, 113 source files |
| Conformance and validator tests with Python 3.10 | Passed |
| Conformance and validator tests with Python 3.14 | Passed |

## Packaging and CI

CI now validates the corpus and covers Python 3.10, 3.11, 3.12, 3.13, and 3.14 on the existing operating-system matrix. A wheel and source distribution were built. Artifact checks confirmed the sdist contains case files, schemas, migration notes, and tooling, while the wheel contains no conformance package. Installing the wheel without dependencies and importing it from outside the checkout passed an expansion smoke test; `conformance` was not importable. All three packaging tests passed against the built artifacts.

## Acceptance audit

| Criterion | Status | Evidence |
|---|---|---|
| Reference architecture reviewed and deviations recorded | Met | Reference adaptation section in `conformance/README.md` |
| Versioned manifest, schemas, offline validator, and editor projection | Met | `manifest.toml`, `schemas/`, `tooling/validate.py` |
| English and German pilots use source expectations and migration mappings | Met | Stable corpus records and per-batch migration notes |
| Full corpus validates before filters apply | Met | Validator pipeline and no-error unfiltered report |
| Stable runs by default; development is opt-in; invalid empty selection fails | Met | Pytest adapter and collection tests |
| Positive and negative preservation cases are represented | Met | Exact expansion and unchanged-output records |
| Validator failures and runtime isolation are tested | Met | `tests/test_conformance_validation.py` and adapter tests |
| Existing suite passes with no runtime behavior change | Met | Baseline 1943 passed; final 2302 passed; runtime source untouched |
| Python compatibility, CI, lint, and packaging are verified | Met | Python 3.10 and 3.14 conformance tests; 3.10 to 3.14 CI matrix; Ruff, mypy, artifact checks |
| Runtime remains dependency-free and tooling stays out of wheels | Met | Empty runtime dependency list and wheel inspection |
| Documentation includes deferred scope and contribution workflow | Met | `conformance/README.md` and migration inventory |

## Retained scope, adaptations, and blockers

The corpus follows Numeralform's portable manifest, schemas, validator, maturity model, adapter, and pytest integration. Abbr2words uses `expand`, maps `locale` to public `lang`, and limits v1 to exact string outputs and reviewed context/initialism options. Structured results, offsets, diagnostics, mutation behavior, exceptions, custom entries, registry parity, and dynamic idempotence remain Python contracts. The full adaptation record is in `conformance/README.md`.

Arabic, Japanese, Korean, Russian, Thai, Vietnamese, and Chinese have three optional script-specific examples each. Their broader unit matrices remain deferred. Planned families were not promoted by sample presence, and no full linguistic coverage is claimed.

No blocking failures remain. Builds emit the existing setuptools warning that `tool.setuptools.license-files` is deprecated in favor of `project.license-files`; this was outside the conformance scope and did not fail builds.