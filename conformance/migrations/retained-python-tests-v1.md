# Retained Python contract tests v1

The portable corpus is an output-conformance subset, not a registry or replacement for Python behavior contracts. Exact source-string output assertions are migrated when the test supplies a reviewed expected literal and the case is in the reviewed v1 batches. Assertions whose expected result is dynamically derived, structural, identity-based, or not an exact output are retained.

Retained categories include:

- caller-provided protected spans and replacement offsets;
- diagnostic candidate/status/reason/provenance fields and candidate-subset properties;
- stateful or public-API behavior outside the allowlisted v1 options;
- unit and currency match identities, offsets, numeric lexeme preservation, rejection reasons, and registry-derived assertions;
- approximate or partial assertions such as substring inclusion and “changed from source” without an exact expected output;
- suite-level inventory/metadata completeness checks;
- idempotence assertions whose expected output is the dynamically computed first invocation;
- custom-entry, mutation/isolation, exception, cache-key, and normalization API tests;
- benchmark and external dependency fixture behavior, which is not portable output conformance.

Language migration status is explicit. English and German direct output suites were migrated in stable batches. Spanish, French, Italian, Dutch, Polish, Swedish, and Turkish have optional planned-family batches. Arabic, Japanese, Korean, Russian, Thai, Vietnamese, and Chinese each have three optional script-specific examples; their broader unit-label matrices and remaining test rows are intentionally deferred. No locale is promoted based on file presence or sample count. Runtime registry parity tests remain separate.
