# Unit expansion output migration v1

Sources: `tests/test_units.py` at target revision `56641ddf11b54e59900d973f962606073d399901`. The suite's direct literal `abbr2words` expectations are represented by 50 distinct output records across English, German, French, and Swedish files. The English `N. meningitidis` expectation is deduplicated to `en-compass-meningitidis-guard`, which also covers the corresponding initialism regression.

| Locale | File | Source functions | New records |
|---|---|---|---:|
| English | `cases/en/units-regression.toml` | preposition collision, year-like values, grouped decimal forms, standalone/partial symbols, complete units, case-sensitive near misses, scientific text guards, directional expansions | 37 |
| German | `cases/de/units-regression.toml` | dotted minute rendering and punctuation | 2 |
| French | `cases/fr/units-regression.toml` | dotted minute rendering and punctuation | 2 |
| Swedish | `cases/sv/units-regression.toml` | reviewed Polynom unit labels | 9 |

Total: 50 records. German cases are stable required cases. French and Swedish remain optional planned-family evidence. Match identities, offsets, numeric formats, registry-driven expected values, substring assertions, inventory completeness, and cases with no exact expected expansion remain Python-only contracts.
