# Conservative English initialism migration v1

Source: `tests/test_conservative_undotted_initialisms.py` at target revision `56641ddf11b54e59900d973f962606073d399901`. Seventeen direct string expectations map one-to-one to `cases/en/conservative-initialisms.toml`.

| Source function | Record group | Count |
|---|---|---:|
| `test_conservative_mode_spells_high_confidence_unknowns` | `en-conservative-{ssp,ptm,hprd,bcr,tst}` | 5 |
| `test_conservative_mode_preserves_safety_cases` | `en-conservative-*` safety groups | 8 |
| `test_conservative_mode_keeps_registered_precedence_and_speech_policy` | `en-conservative-{bbc-tst,mit-ceo}` | 2 |
| `test_unicode_neighbors_do_not_extend_or_throw` | `en-conservative-unicode-*` | 2 |

Total: 17. The source suite's idempotence assertions remain Python tests because they compare a second result to a dynamically computed first result and do not provide an exact output literal. The protected-span, diagnostic, replacement-offset, and candidate-subset assertions also remain Python-only contracts.
