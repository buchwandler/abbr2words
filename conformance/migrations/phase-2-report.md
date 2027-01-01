# Phase 2 conformance migration report

## Scope and decision

Completed the v1-compatible portable output migration without production behavior changes. The manifest and case schema remain version 1. Structured operations were classified separately in [`phase-2-v2-review.md`](phase-2-v2-review.md); no v2 schema or adapter changes were made.

## Inventory and ledger

The starting revision was `905b73b3417ecdb5b2e428cc741aba41399b233`, using Python 3.13.17. The baseline corpus had 450 records: 319 stable, 131 planned, and no development records.

The final corpus has 1,115 records: 433 stable, 682 planned, and no development records. The manifest still describes 62 locale families. The 665 new phase-2 vectors span 45 locale-owned TOML files: 114 stable records and 551 planned records. No family was promoted.

The assertion-level ledger has 6,684 rows: 664 `migrate`, 401 `duplicate`, 5,619 `retained`, and no `blocked` rows. The totals include assertion, parameter, loop, collection, and external-data inventory rows. A request-and-expectation reconciliation checked all 1,065 output assertion rows marked migrate or duplicate against their target corpus records. Retained baseline assertions were matched against the final Python test tree. The ledger is `phase-2-ledger.csv`.

### Family counts

The table lists phase-2 additions and final corpus totals. Four nonzero families have no phase-2 file: Dutch 3, Polish 4, Swedish 46, and Turkish 6. Other families not listed have zero records.

| Family | Added | Final total |
|---|---:|---:|
| am | 2 | 2 |
| ar | 30 | 33 |
| az | 2 | 2 |
| be | 2 | 2 |
| bn | 2 | 2 |
| ca | 2 | 2 |
| ce | 2 | 2 |
| cs | 1 | 1 |
| cy | 2 | 2 |
| da | 2 | 2 |
| de | 21 | 122 |
| en | 93 | 311 |
| eo | 2 | 2 |
| es | 19 | 43 |
| fa | 2 | 2 |
| fi | 2 | 2 |
| fr | 13 | 28 |
| he | 2 | 2 |
| hi | 2 | 2 |
| hu | 2 | 2 |
| hy | 2 | 2 |
| id | 2 | 2 |
| is | 2 | 2 |
| it | 18 | 30 |
| ja | 41 | 44 |
| kn | 2 | 2 |
| ko | 63 | 66 |
| kz | 2 | 2 |
| lt | 2 | 2 |
| lv | 2 | 2 |
| mn | 2 | 2 |
| no | 2 | 2 |
| pt | 1 | 1 |
| ro | 2 | 2 |
| ru | 82 | 85 |
| sk | 2 | 2 |
| sl | 2 | 2 |
| sr | 2 | 2 |
| te | 2 | 2 |
| tet | 2 | 2 |
| tg | 2 | 2 |
| th | 77 | 80 |
| uk | 2 | 2 |
| vi | 73 | 76 |
| zh | 71 | 74 |

## Parity and execution

The loader reports 1,115 records, 433 selected by default, no validation errors, and no gaps. Default collection matched exactly the 433 stable loader IDs. `--conformance-all` collection matched all 1,115 loader IDs, including every planned record. The all-maturity adapter run passed every case.

A temporary mutation changed a reviewed English TOML output from `Doctor Smith` to `PHASE2_MUTATION`. The selected pytest case failed with the mutated expectation visible in the adapter diagnostic. The expected output was restored, and the selected case passed again.

The retained Python contracts cover structured unit and currency match identity and spans, replacement metadata, diagnostics, annotations and protected spans, registry-derived assertions, custom entries and mutation, and Python API, cache, call-order, exception, packaging, and isolation behavior. The specific v2 boundary is documented separately.

## Coverage comparison

| Run | Statements covered | Branches covered | Coverage |
|---|---:|---:|---:|
| Baseline full pytest | 3,145 / 3,524 | 680 / 850 | 87.45% |
| Final default pytest | 3,133 / 3,524 | 668 / 850 | 86.90% |
| Final all-maturity pytest | 3,145 / 3,524 | 680 / 850 | 87.45% |

The default-only reduction is due to planned cases remaining opt-in. The mandatory all-maturity run restores baseline line and branch coverage, with no per-file coverage decreases. A Python registry fallback regression test also preserves the lazy common-unit registration path.

## Schema, CI, and guard

There are no schema changes. The new pytest option `--conformance-all` includes stable, development, and planned records; local default selection remains stable, while `--conformance-development` remains development-only. CI runs all-maturity conformance and the portable-literal guard on the Ubuntu Python 3.10 matrix cell. Existing full-suite matrix runs remain in place.

The portable-literal guard checks direct equality assertions comparing `abbr2words(...)` or `.expand(...)` with a string literal. It uses retained ledger rows with specific rationales as its exception allowlist. It does not ban arbitrary string assertions or structured Python contracts.

## Verification

| Command or evidence | Result |
|---|---|
| `python -m conformance.tooling.validate --json` | 1,115 records, 433 selected, zero errors or gaps |
| Loader versus pytest collected case IDs | Exact match for 433 default and 1,115 all-maturity IDs |
| `python -m pytest --collect-only -q` | Passed |
| `python -m pytest -q` | Passed |
| `python -m pytest -q --conformance-all` | Passed |
| All-maturity adapter execution | All 1,115 records passed |
| Temporary wrong-output mutation | Expected selected-case failure; restored case passed |
| `python -m scripts.check_conformance_literals` | Passed, no unledgered direct output literals |
| `ruff check .` | Passed |
| `ruff format --check .` | Passed |
| `python -m compileall -q abbr2words tests scripts conformance/tooling` | Passed |
| `python -m mypy abbr2words examples` | Passed, 113 source files |
| `python -m build` | Passed; emitted the existing setuptools license-files deprecation warning |
| `python -m pytest -q tests/test_packaging.py` | Passed after the final distribution build |
| `git diff --check` | Passed |

No blocking parity issues remain. Structured v2 work remains unapproved and outside this migration.
