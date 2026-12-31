# English initialism false-positive migration v1

Source: `tests/test_initialism_false_positives.py` at target revision `56641ddf11b54e59900d973f962606073d399901`. The source suite supplies 48 direct rows and 47 unique input/output pairs after the duplicate `THE QUICK BROWN FOX` row. Forty-six unique records map to this file; `THE QUICK BROWN FOX` is deduplicated to `en-conservative-quick-fox`, which covers both source rows. IDs encode each exact token or structured form. Locale-specific, hyphen-compound, and code-like cases are migrated in the language-family files and documented separately.

| Source function | Records | Count |
|---|---|---:|
| `test_conservative_mode_preserves_ordinary_uppercase_words` | `en-false-token-*` | 18 |
| `test_conservative_mode_preserves_uppercase_prose_runs` | two unique runs here; quick-fox mapped to existing record | 2 here, 3 source rows |
| `test_reviewed_honorific_can_expand_without_spelling_the_surname` | `en-false-honorific-dr-smith` | 1 |
| `test_unknown_two_letter_forms_are_not_guessed` | `en-false-two-letter-*` | 11 |
| `test_structured_and_protected_forms_are_not_claimed_by_conservative_fallback` | `en-false-structured-*` | 10 |
| `test_lexical_acronyms_remain_lexical` | `en-false-lexical-*` | 4 |

Total in file: 46. Source parameter values are preserved as case inputs and notes identify the originating function. `test_caller_protected_spans_cover_structured_text` remains Python-only because the portable API adapter intentionally does not expose protected spans.
