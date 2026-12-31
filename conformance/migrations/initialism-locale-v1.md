# Locale initialism migration v1

Source: `tests/test_initialism_false_positives.py` at target revision `56641ddf11b54e59900d973f962606073d399901`. Literal `abbr2words` expectations are copied unchanged. English and German data are stable required records; the Spanish, French, and Italian pilot records remain optional and those locale families remain `planned` because a handful of initials does not establish language maturity.

| Locale | File | Source functions | Count |
|---|---|---|---:|
| English | `cases/en/initialism-default-policy.toml` | locale registrations, locale isolation, lowercase aliases | 6 |
| German | `cases/de/initialism-regression.toml` | locale registrations, isolation, hyphen compounds, code guards | 11 |
| Spanish | `cases/es/initialism-regression.toml` | reviewed locale initialisms | 1 |
| French | `cases/fr/initialism-regression.toml` | reviewed locale initialisms and `UE` isolation | 2 |
| Italian | `cases/it/initialism-regression.toml` | reviewed locale initialisms | 1 |

Total: 21 distinct records. Diagnostic reason and registered-entry-ID assertions remain Python tests. The non-linguistic identity and offset assertions in the unit/currency test suites are not represented by these output cases.
