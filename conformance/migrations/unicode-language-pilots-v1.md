# Unicode language pilot migration v1

Sources: `tests/test_ar.py`, `tests/test_ja.py`, `tests/test_ko.py`, `tests/test_ru.py`, `tests/test_th.py`, `tests/test_vi.py`, and `tests/test_zh.py` at target revision `56641ddf11b54e59900d973f962606073d399901`. Three exact output cases per suite were selected as initial script-specific samples. All are optional and remain in planned locale families.

| Family | Coverage sample | Count | File |
|---|---|---:|---|
| Arabic | title expansion, Gregorian-era context, Latin-initialism guard | 3 | `cases/ar/unicode-pilot.toml` |
| Japanese | number marker, plain-word guard, Celsius quantity | 3 | `cases/ja/unicode-pilot.toml` |
| Korean | number marker, numeric-word guard, Celsius quantity | 3 | `cases/ko/unicode-pilot.toml` |
| Russian | lexical expansion, numeric reference, ambiguous one-letter guards | 3 | `cases/ru/unicode-pilot.toml` |
| Thai | title expansion, era form, ambiguous committee guard | 3 | `cases/th/unicode-pilot.toml` |
| Vietnamese | page reference, city abbreviation, mixed address context | 3 | `cases/vi/unicode-pilot.toml` |
| Chinese | number marker, reference-word guard, unit alias | 3 | `cases/zh/unicode-pilot.toml` |

The larger unit-label matrices, inventory parity checks, alias normalization, registry metadata, and remaining script-specific rows stay in Python tests. These samples do not imply broad language coverage or maturity.
