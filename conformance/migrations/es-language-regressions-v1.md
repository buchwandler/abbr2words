# Spanish language regression migration v1

Sources: `tests/test_es.py`, `tests/test_locale_overlays.py`, and `tests/test_quantity_matches.py` at target revision `56641ddf11b54e59900d973f962606073d399901`.

- Eleven locale-overlay and high-confidence abbreviation records in `cases/es/locale-overlay.toml`, including the `es_MX` `Blvd.` variant and the `mar.` lexical collision. The base `Blvd. Juárez` request is shared with `test_es.py` rather than duplicated.
- Twelve exact currency-text preservation records in `cases/es/quantity-output.toml`, shared by `test_es.py` and `test_quantity_matches.py`.
- One reviewed Spanish initialism record remains in `cases/es/initialism-regression.toml`.

All Spanish files remain optional while `es` maturity is `planned`. Currency identity/offset and registry lemma assertions remain Python-only contracts.
