# English Lexhint initialism benchmark

This standalone development tool inventories English dictionary senses carrying Lexhint's exact `initialism` tag and evaluates their source forms with abbr2words. It does not change runtime normalization, initialism policies, or abbreviation registries. A Lexhint label is lexical evidence, not proof of a pronunciation defect.

## Setup and invocation

Lexhint is an optional benchmark dependency and is not added to abbr2words runtime requirements:

```bash
python -m pip install -e ".[benchmark]"
```

Install a local English dictionary artifact explicitly. Pin its published version and source edition for reproducibility:

```bash
lexhint dataset download en \
  --variant dictionary \
  --source-variant native \
  --version 2026.09.09
```

Run the benchmark against that already-installed artifact:

```bash
python benchmark/initialisms.py \
  --dataset-version 2026.09.09 \
  --source-variant native \
  --output /tmp/abbr2words-english-initialisms.json
```

Replace the example version with the exact installed version selected by `lexhint dataset list --language en --variant dictionary`. `--source-variant` is `native` or `english`. The report is written to stdout when `--output -` is used. Full reports contain dictionary-derived text and should not be committed by default.

The benchmark opens the local artifact read-only. It does not contact the network or install data. If Lexhint or the requested artifact is missing, it exits nonzero and prints an install command. Dataset installation is a separate, explicit operator action.

## Inventory and report

The inventory includes every dictionary sense tagged exactly `initialism`, including senses with no IPA. It preserves the exact display spelling and case, entry forms and pronunciations, sense tags and metadata, source IDs, dataset metadata and provenance. Exact duplicate rows are deduplicated; different display cases and distinct sense evidence remain separate.

Non-initialism senses tagged `abbreviation` are reported separately when they share an exact headword with an initialism-tagged sense. The report also includes deterministic source-entry, candidate-entry, candidate-sense, related-sense, ambiguity and unsupported-shape totals. Forms outside the generic ASCII uppercase/dotted fallback shapes remain visible in `unsupported_forms`; they are not silently discarded and may still have a registered runtime rule.

Coverage is limited to the selected dataset version, capabilities and retained source labels. Tag-only enumeration does not cover every abbreviation sense or every spoken initialism. The report records Lexhint and dataset identity, schema, capabilities, source metadata, abbr2words version, and Git revision/worktree state when available.

## Policy evaluation and classifications

Each exact candidate source form is evaluated with the public abbr2words APIs in `dotted_only`, `conservative_undotted`, and `spell_undotted` modes. The default registered-entry policy (`registered_initialism_mode="expand"`) is reported separately from the registered spelling opt-in (`registered_initialism_mode="spell"`). Actual output, diagnostic decisions, replacement spans and rule provenance are retained.

`benchmark/expected_initialisms.json` contains a small reviewed set of exact source/mode expectations with rationale. A matching expectation is `expected`; a mismatch is `failure`. Other outcomes remain visible as:

- `review`: Lexhint has pronunciation evidence but no independently reviewed text expectation exists;
- `insufficient_evidence`: neither a reviewed text expectation nor pronunciation evidence is available;
- `unsupported`: the selected policy rejected the source shape.

IPA is not mechanically converted into expected text, and a dictionary label alone never establishes a confirmed pronunciation failure. The benchmark does not validate audible TTS pauses.

## Data and licensing

The Lexhint Python package is Apache-2.0 licensed. Dictionary data is distributed separately and has its own source and redistribution terms. Lexhint documents Wiktionary-derived text as dual-licensed under CC BY-SA 4.0 and GFDL; Wiktextract, Kaikki, FrequencyWords and OpenSubtitles have separate terms. Review upstream terms before redistributing generated reports or derived dictionary text. The benchmark does not vendor the dataset or commit full generated reports.

## Verification

Run from the repository root:

```bash
python -m pytest tests/test_lexhint_initialism_benchmark.py -q
python -m pytest tests/test_lexhint_initialism_benchmark.py tests/test_initialisms.py tests/test_initialism_false_positives.py -q
python -m pytest
python -m ruff check benchmark tests/test_lexhint_initialism_benchmark.py
python -m ruff format --check benchmark tests/test_lexhint_initialism_benchmark.py
python benchmark/initialisms.py --help
```

Fixture tests require no live Lexhint dataset. For local integration, install Lexhint and an exact dictionary artifact as above, run the documented benchmark command, then inspect the report's provenance, totals, mode outcomes and classifications. Record a missing-artifact or unavailable-dataset result as blocked rather than claiming the integration passed.
