# English initialism migration v1

Source: `tests/test_initialisms.py` at target revision `56641ddf11b54e59900d973f962606073d399901`. Forty-three direct `abbr2words` string expectations map one-to-one to stable IDs in `cases/en/initialisms-regression.toml`. Expected strings were copied from test literals. Every record freezes `context=true`, `initialism_case=source`, and `registered_initialism_mode=expand`; the nine registered `ID` form cases preserve requested locale `en`, `en-us`, or `en-gb` and exercise `dotted_only`, `spell_undotted`, and `conservative_undotted`. Other mode-specific boundary cases record the mode override explicitly.

| Source function | Record groups | Count |
|---|---|---:|
| `test_generic_dotted_initialisms_expand_source_graphemes` | `en-generic-dotted-*` | 9 |
| `test_generic_initialism_fallback_is_bounded` | `en-generic-boundary-*`, including unchanged boundaries | 5 |
| `test_initialism_fallback_preserves_sentence_punctuation_and_source_offsets` | `en-generic-sentence-punctuation` | 1 |
| `test_registered_entries_outrank_generic_initialism_fallback` | `en-generic-registered-priority` | 1 |
| `test_english_case_split_and_i_d_policy` | `en-case-split-*` | 5 |
| `test_compass_context_is_positive_and_biological_names_are_protected` | `en-compass-*` | 7 |
| `test_geographic_abbreviations_are_conservative` | `en-geographic-*` | 3 |
| `test_english_id_forms_expand_in_all_modes` | `en-id-{en,us,gb}-{dotted,spell-undotted,conservative}` | 9 |
| `test_english_id_boundaries_and_other_initialism_modes` | `en-id-boundary-*` | 3 |

Total: 43. The source-offset and registered-provenance checks remain in Python. `test_english_id_respects_protected_spans` remains in Python because v1 has no portable protected-span option.
