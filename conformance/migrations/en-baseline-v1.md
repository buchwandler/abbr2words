# English baseline migration v1

Source: `tests/test_en.py` at target revision `56641ddf11b54e59900d973f962606073d399901`. All 23 parameter/standalone expectations were copied from reviewed source literals, not generated from runtime output. Effective requests are `operation=expand`, `locale=en`, `context=true`, `initialism_mode=dotted_only`, `initialism_case=source`, and `registered_initialism_mode=expand`, except spelling rows override the registered mode to `spell`.

| Source function and row | New ID | Input | Exact output | Count |
|---|---|---|---|---:|
| `test_guarded_undotted_english_forms_expand`, rows 1-11 | `en-mr-doron`, `en-title-doctor`, `en-title-doctor-ann`, `en-title-mrs`, `en-title-ms`, `en-title-professor`, `en-volume-six`, `en-volume-fifty`, `en-versus-tigers-yankees`, `en-ltd-acme`, `en-ltd-inc-acme` | Parameterized literals in source order | Corresponding existing expected literals | 11 |
| `test_guarded_undotted_english_forms_leave_non_matching_context_unchanged`, rows 1-5 | `en-guard-doctor-variable`, `en-guard-doctor-equals`, `en-guard-volume-fragment`, `en-guard-ltd-fragment`, `en-guard-ltd-inc` | Parameterized literals in source order | Exact unchanged input | 5 |
| `test_bibliographic_entries_keep_semantic_default_expansion`, rows 1-3 | `en-bibliographic-pages-dotted`, `en-bibliographic-pages-undotted`, `en-bibliographic-editors` | `pp. 12`; `pp 12`; `Smith, eds.` | `pages 12`; `pages 12`; `Smith, editors.` | 3 |
| `test_bibliographic_entries_can_spell_the_source_form`, rows 1-3 | `en-spell-pages-dotted`, `en-spell-pages-undotted`, `en-spell-editors` | Same three inputs | `p p 12`; `p p 12`; `Smith, e d s.` | 3 |
| `test_bibliographic_eds_requires_a_reviewed_context_shape` | `en-guard-editors-ordinary` | `eds. discussed below` | Exact unchanged input | 1 |

Total: 23 source expectations and 23 independent corpus records. Original Python assertions remain in place while parity is reviewed. Negative preservation is intentional observable behavior, not an absent expectation.
