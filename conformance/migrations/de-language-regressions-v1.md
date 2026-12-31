# German language regression migration v1

Sources: `tests/test_de.py` and `tests/test_de_spokenform_regressions.py` at target revision `56641ddf11b54e59900d973f962606073d399901`. Expected strings were copied from test literals.

| Source area | New records | Existing case mappings |
|---|---:|---|
| `test_german_compound_aliases` and punctuation-combination case | 11 | none |
| high-confidence entries | 8 | none |
| ordinary abbreviation expansion and exact guards | 11 | none |
| missing abbreviations, sentence punctuation, adjacency and longer-token guards | 23 | none |
| explicit company spelling and model tokens | 9 | none |
| spoken-form lexical regression | 6 | `ABC-123` and `HH-GT` map to existing code-guard IDs |
| minimum/minute and `St.` context tests | 0 | five expectations reuse `de/guards.toml` |

Total: 68 new records, plus the mapped guard expectations. Replacement metadata, custom registry inspection, and state reset remain Python-only contracts.
