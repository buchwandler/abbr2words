# Date context and locale overlay migration v1

Sources: `tests/test_date_context.py` and `tests/test_locale_overlays.py` at target revision `56641ddf11b54e59900d973f962606073d399901`.

| Locale | Records | Source |
|---|---:|---|
| Italian | 4 | `test_italian_month_and_title_contexts_use_one_canonical_entry` |
| Spanish and `es_MX` | 2 | `test_mexican_spanish_blvd_overlay_is_local_to_es` |

The six exact `abbr2words` output literals map one-to-one to `cases/it/date-context.toml` and `cases/es/locale-overlay.toml`. These are optional planned-family evidence. Custom-entry date behavior, context enum validation, registry identity, and currency-overlay identity assertions remain Python-only contracts.
