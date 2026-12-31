# Quantity expansion output migration v1

Sources: `tests/test_quantity_matches.py` and `tests/test_es.py` at target revision `56641ddf11b54e59900d973f962606073d399901`. Sixty-nine exact output expectations map to stable-pilot and optional files. Exact source-preservation inputs are literal rows in the source tests. Spanish currency records are shared between the two source suites. German magnitude output records cover the explicit replacement result and standalone expansion.

| Locale | Records | Migrated cases |
|---|---:|---|
| English | 27 | currency text preservation, temperature-alias lexical guards, repeated temperature expansion, compact-code guards |
| German | 12 | exact standalone/structured false-positive guards and magnitude expansion |
| French | 11 | currency text preservation and lexical `min.` expansion |
| Spanish | 12 | currency text preservation, shared by `test_es.py` and `test_quantity_matches.py` |
| Italian | 7 | currency text preservation |

Total: 69. French, Spanish, and Italian files remain optional planned-family evidence. Structural currency identities and offsets, registry-derived assertions, and non-output currency matching tests remain Python-only contracts.
