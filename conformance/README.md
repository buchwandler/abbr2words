# Portable conformance corpus

This directory defines version 1 of Abbr2words' implementation-independent output corpus. It describes observable string-expansion behavior. It is not a second registry, an engine, a benchmark, a replacement for Python API tests, or a claim of full linguistic coverage. Runtime behavior and runtime dependencies are unchanged.

## Contract and layout

`manifest.toml` is authoritative for locale-family inventory, required and optional files, stable IDs, and maturity. Both `schema_version` and `case_version` are currently `1`. The closed schemas in `schemas/` define the manifest, raw TOML files, merged effective records, and a Draft 4 editor projection for Taplo. The editor projection is convenience only. The offline validator is authoritative.

Case files are UTF-8 TOML. Each file has a nonempty `[[test]]` array and may have `[defaults]`. Defaults shallow-merge into each record. Record properties replace defaults, including explicit `false`. Required effective properties are `operation` and `locale`. Required record properties are `id`, `input`, and `outputs`.

```toml
#:schema ../../schemas/cases.taplo.schema.json
[defaults]
operation = "expand"
locale = "en"
context = true

[[test]]
id = "en-title-doctor"
input = "Dr. Smith"
outputs = ["Doctor Smith"]

[[test]]
id = "en-ordinary-word-guard"
input = "doctor variable"
outputs = ["doctor variable"]
```

IDs are globally unique lowercase ASCII slugs. Input and output strings are exact Unicode text. Matching does not trim, normalize Unicode, fold case, collapse whitespace, or remove punctuation. An unchanged output is a first-class expectation. Outputs must be nonempty arrays of unique strings. Multiple alternatives are allowed only when reviewed evidence justifies them. Never copy current runtime output as an oracle. Copy an existing reviewed expected literal or obtain language review.

The supported request vocabulary is:

| Property | Meaning | Effective default |
|---|---|---|
| `operation` | Only `expand` is defined in v1. | Required after merge |
| `locale` | Exact requested language or region string passed to the public API. | Required after merge |
| `context` | Enable or disable contextual expansion. | `true` |
| `initialism_mode` | `dotted_only`, `conservative_undotted`, or `spell_undotted`. | `dotted_only` |
| `initialism_case` | `source`, `upper`, or `lower` rendering for initialism fallback. | `source` |
| `registered_initialism_mode` | `expand` or `spell` for reviewed registered entries. | `expand` |

No arbitrary keyword arguments or Python-specific values are permitted. These defaults are frozen by the validator and adapter for v1. Tests of API defaults remain Python contracts. The locale syntax accepts BCP 47-like hyphen or underscore forms. Stored locale text is not normalized. The manifest's `locale_aliases` maps declared three-letter language aliases to a two-letter family for ownership and selection. Region-specific requests stay in the corresponding base family, for example `en_GB` belongs to `en` and `zh_CN` belongs to `zh`.

## Maturity and current inventory

Maturity governs corpus obligations, not runtime quality.

- `stable` obligations are required and run by default.
- `development` data is validated, but its gaps are reported separately and it runs only with the pytest opt-in.
- `planned` families may have optional evidence, but those records do not run by default. File presence or sample count never promotes a family.

At this revision the manifest describes 62 families and the corpus contains 1,115 records: 433 stable, 682 planned, and 0 development. Stable English and German contain 311 and 122 records, respectively. All other nonzero families remain planned optional samples. These numbers report inventory only, not linguistic completeness; per-family counts are in [`migrations/phase-2-report.md`](migrations/phase-2-report.md). Migration notes record exact source mappings and deferred Python contracts in [`migrations/`](migrations/).

The loader validates the entire corpus before applying filters. It rejects malformed schemas, unknown fields, duplicate IDs and requests, conflicting outputs, unsafe or unlisted files, wrong family ownership, and missing stable obligations. Validation is independent of the runtime package. Execution goes through the public `abbr2words` API in `tooling/adapter.py`, with mutable shared state reset around each case.

## Commands

Install the existing development extra first. It contains the validator's `jsonschema` dependency and conditional `tomli` for Python 3.10. Neither is a runtime dependency.

```sh
python -m conformance.tooling.validate
python -m conformance.tooling.validate --locale en
python -m conformance.tooling.validate --locale de --json
python -m pytest -q tests/test_conformance.py
python -m pytest -q tests/test_conformance.py --conformance-locale en
python -m pytest -q tests/test_conformance.py --conformance-locale en --conformance-locale de
python -m pytest -q tests/test_conformance.py --conformance-development
python -m pytest -q tests/test_conformance.py --conformance-all
```

The validator always checks every file before selecting records. Repeat `--locale` to select more than one family or exact locale. A family containing only planned records has no default executable cases, so selecting it without `--conformance-all` is an empty-selection error. By default pytest selects stable records. `--conformance-development` adds development records, not planned records; `--conformance-all` includes stable, development, and planned records. CI runs the corpus at all maturities with `python -m pytest -q tests/test_conformance.py --conformance-all`. The pytest flags apply when `tests/test_conformance.py` is collected, so unrelated test selections are not affected by an unused conformance filter.

## Migration and contribution checklist

1. Start from an existing exact assertion or reviewed language evidence. Do not query the implementation to invent expected strings.
2. Record the original test path, function, parameter row, and effective request options in a case `note` and the matching migration note. Preserve the old Python assertion until parity is reviewed.
3. Give every assertion a stable ID. Keep both positive expansion and negative preservation cases. Keep structural identities, offsets, diagnostics, mutation behavior, exceptions, custom entries, registry parity, and dynamic idempotence in Python tests.
4. Check family ownership, locale spelling, shallow defaults, options, exact whitespace and punctuation, duplicate requests, and required manifest declarations. Changing runtime behavior to satisfy a migrated row is not permitted.
5. Run unfiltered validation and the conformance test. Run affected source suites, Ruff checks, and mypy. Review the migration note and retained-test inventory with the batch.
6. Keep sparse samples optional and use maturity to state obligations honestly. Do not copy runtime inventories into the corpus.


## Portable literal guard

`python -m scripts.check_conformance_literals` checks direct equality assertions that compare `abbr2words(...)` or an `.expand(...)` result with a string literal. It does not prohibit arbitrary strings, dynamic expectations, structured-result assertions, or other Python contracts. Existing intentional direct-output contracts are allowlisted only by matching retained rows in `migrations/phase-2-ledger.csv`, including their source, test function, expression, and rationale. New portable output cases belong in TOML; an intentional Python-only exception needs a retained ledger row with a specific rationale.
V1 fields and meanings are immutable. A compatible new field needs schema and documentation changes plus migration guidance. Incompatible request or comparison semantics require a new case contract version. Update the manifest inventory and source-to-ID notes with every migration batch.

## Reference adaptations

Numeralform commit `656efd50fc7b222120b12b73a995b0ae2388248b` was used as the structural reference. Abbr2words reuses its versioned TOML manifest, raw and effective schemas, Taplo projection, offline validation pipeline, stable/development/planned maturity, public-API adapter, and scoped pytest selection. Target source revision at reconnaissance was `56641ddf11b54e59900d973f962606073d399901`.

Abbr2words-specific adaptations are deliberate: the only operation is `expand`; corpus `locale` maps to the public API's `lang`; request options are the reviewed context and initialism modes; exact string output is the only portable operation in v1. Structured replacements, diagnostics, offsets, and registry identities remain Python tests. The manifest inventories all 62 base families, while only English and German are stable. Regional and script locales remain owned by their base family. Corpus data and tooling are included in source distributions but excluded from wheels. No numeral-specific concepts or runtime registry were copied.

## Packaging

The corpus and tooling are included in source distributions for review and source testing. They are excluded from wheels. The installed package remains `abbr2words` only and has no validator or test dependency. CI validates the corpus and tests Python 3.10 through 3.14.
