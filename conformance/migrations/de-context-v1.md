# German context and guard pilot v1

Sources: `tests/test_api.py` and `tests/test_de.py` at target revision `56641ddf11b54e59900d973f962606073d399901`. Expected strings below are copied from source assertions. Effective defaults are `operation=expand`, `locale=de`, `context=true`, `initialism_mode=dotted_only`, `initialism_case=source`, and `registered_initialism_mode=expand`; `de-fr-context-disabled` sets `context=false`.

| Source function and row | New ID | Input | Exact output | Source assertion occurrences |
|---|---|---|---|---:|
| `tests/test_api.py::test_german_context_for_fr` row 1; `test_context_mode_is_respected_independent_of_call_order` context-true rows | `de-fr-person-context` | `Fr. Klein` | `Frau Klein` | 3 |
| `tests/test_api.py::test_german_context_for_fr` row 2 | `de-fr-weekday-context` | `am Fr.` | `am Freitag.` | 1 |
| `tests/test_api.py::test_context_mode_is_respected_independent_of_call_order` context-false rows; `test_context_can_be_disabled` | `de-fr-context-disabled` | `Fr. Klein` | `Freitag Klein` | 3 |
| `tests/test_de.py::test_german_minimum_and_minute_expansion` row 1 | `de-minimum-context` | `min. 5 Zeichen` | `minimal 5 Zeichen` | 1 |
| Same function, row 2 | `de-minute-name-preserved` | `Min. Beispiel` | Exact unchanged input | 1 |
| Same function, row 3 | `de-minimum-upper-guard` | `MIN. warten` | Exact unchanged input | 1 |
| `tests/test_de.py::test_german_st_is_guarded_by_name_context` row 1 | `de-st-name-context` | `St. Pauli` | `Sankt Pauli` | 1 |
| Same function, row 2 | `de-st-ordinary-word-guard` | `St. ist eine Abkürzung` | Exact unchanged input | 1 |

Total: 8 corpus records map to 12 existing assertion occurrences. The context call-order/reset assertions stay in Python because they verify shared expander state and call-order independence, not just linguistic output. All original assertions remain during parity review.
