# Phase 2 structured contract review and v2 decision

## Decision

Complete this migration with v1 output vectors and keep structured, dynamic, and Python API contracts in pytest. Do not change the schema, loader, validator, adapter, or runtime for v2 without separate approval of an operation-specific design. The candidates below are a scoped follow-up proposal, not approved implementation work.

## Classification

| Contract family | Current Python coverage | Why v1 cannot represent it | Treatment in this migration |
|---|---|---|---|
| Unit and currency matches | `tests/test_quantity_matches.py`, `tests/test_units.py`, plus locale-specific unit tests | Ordered match records expose source and value spans, exact lexemes, symbols, canonical identity, language, category, and optional metadata. Negative and protected-span cases also assert match selection, not only expanded text. | Retain in pytest. Consider explicit `unit_matches` and `currency_matches` operations in a separately reviewed v2 design. |
| Expansion and replacement records | `tests/test_expansion_result.py`, `tests/test_undotted_initialisms.py`, and replacement assertions in language tests | A replacement result contains ordered source ranges, matched source text, replacement text, rule identity, kind, and optional fields. Reconstruction and non-overlap are invariants, not v1 output fields. | Retain structural and provenance assertions in pytest. Consider an explicit `expand_with_replacements` operation. |
| Candidate diagnostics and reports | `tests/test_conservative_undotted_initialisms.py`, `tests/test_initialism_candidate_report.py`, `tests/test_quantity_matches.py`, and related diagnostic tests | Candidate enumeration, reason codes, decision stages, and registry-derived fields can expose implementation policy rather than portable expansion behavior. | Keep in pytest. Exclude diagnostics from the initial v2 proposal unless their public semantics are independently specified and stable. |
| Annotations and protected spans | `tests/test_annotations.py` and protected-span tests across the suite | Annotation objects and validation are Python API contracts. Protected-span input is not a v1 option, and any structured representation needs explicit coordinate and overlap semantics. | Keep annotation object behavior in pytest. A later structured operation may accept declarative spans with specified Unicode code-point offsets. |
| Custom entries, variants, and mutation | `tests/test_custom_entry_api_parity.py`, `tests/test_custom_speech_strategy.py`, `tests/test_customization.py`, and bulk/customization tests | Behavior includes Python validation, compiled regex handling, state isolation, mutation, and speech strategies. Arbitrary callbacks or Python objects are not portable data. | Keep in pytest. Consider only a constrained declarative custom-entry subset after defining portable guards and ordered variants. |
| Registry, fixture, and benchmark contracts | `tests/test_registry_parity.py`, registry inventory tests, external fixture and benchmark tests | These verify source data, registry completeness, provenance, snapshots, or benchmark behavior, rather than user-facing conformance vectors. | Keep separate from the normative corpus and preserve source provenance. |
| Exception, type, cache, call-order, and isolation contracts | API, packaging, annotation, and customization tests | These assert Python execution and object behavior rather than portable output. | Retain in pytest. |

The ledger currently has 6,684 rows: 664 `migrate`, 401 `duplicate`, 5,619 `retained`, and no `blocked` rows. It includes assertion, parameter, loop, collection, and external-data inventory rows, so these totals are ledger rows rather than test counts. The detailed source disposition is `phase-2-ledger.csv`; broader retained categories are documented in `retained-python-tests-v1.md`.

## Scoped follow-up design

If a separate v2 review is approved, evaluate these candidates, with the first two in the initial scope:

1. `unit_matches` and `currency_matches` return ordered records with source and value offsets, exact source lexemes, symbols, and reviewed identity fields. Define empty-match behavior and required, nullable, and optional fields explicitly.
2. `expand_with_replacements` returns exact output plus ordered replacement records. Define source-relative Unicode code-point offsets, stable rule identity, and which metadata is normative. Do not expose implementation priorities or Python context objects by default.
3. A custom expansion operation is deferred until a declarative input model can express only portable strings, aliases, flags, and ordered variants. Compiled-regex dialects and executable callbacks remain Python-specific.

Any approved design must add strict operation-specific request and expectation schemas, preserve v1 compatibility, define absent versus null semantics, and add loader, validator, adapter, and negative validation tests together. Diagnostics, registry snapshots, arbitrary custom objects, and runtime changes are outside this first v2 scope.

## Acceptance for this review

No v2 schema or runtime changes are made here. Structured assertions remain covered by pytest and are traceable in the phase-2 ledger. A future v2 implementation requires separate design approval and a revised task checklist.
