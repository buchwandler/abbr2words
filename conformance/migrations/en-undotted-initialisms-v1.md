# Undotted English initialism migration v1

Source: `tests/test_undotted_initialisms.py` at target revision `56641ddf11b54e59900d973f962606073d399901`. Nineteen new exact output records map to `cases/en/undotted-initialisms.toml`. The `pp. 12` spelling expectation is a twentieth source assertion and maps to the existing `en-spell-pages-dotted` record because its exact request and output are identical.

| Source function group | New records |
|---|---:|
| default unknown-initialism and compatibility matrix | 5 |
| source-case spelling, case-policy split and semantic precedence | 4 |
| registered surface-mode cases | 2 |
| roman-like, structured and hyphenated guards | 5 |
| broad headline mode | 2 |
| replacement result string | 1 |
| total new records | 19 |

Source-aligned replacement metadata, protected spans, shared-cache identity, and invalid-option exceptions remain Python-only contracts.
