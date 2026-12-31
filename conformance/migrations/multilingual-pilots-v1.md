# Additional language pilot migrations v1

These optional records are direct exact output expectations from existing language suites. They are evidence samples, not maturity promotion or a claim of full language coverage.

| Family | Source suite | Records | Optional file |
|---|---|---:|---|
| Dutch | `tests/test_nl.py` | 3 | `cases/nl/expansion-pilot.toml` |
| Polish | `tests/test_pl.py` | 4 | `cases/pl/expansion-pilot.toml` |
| Swedish | `tests/test_sv.py` | 38 | `cases/sv/expansion-pilot.toml` |
| Turkish | `tests/test_tr.py` | 6 | `cases/tr/expansion-pilot.toml` |
| Arabic | `tests/test_ar.py` | 3 | `cases/ar/unicode-pilot.toml` |
| Japanese | `tests/test_ja.py` | 3 | `cases/ja/unicode-pilot.toml` |
| Korean | `tests/test_ko.py` | 3 | `cases/ko/unicode-pilot.toml` |
| Russian | `tests/test_ru.py` | 3 | `cases/ru/unicode-pilot.toml` |
| Thai | `tests/test_th.py` | 3 | `cases/th/unicode-pilot.toml` |
| Vietnamese | `tests/test_vi.py` | 3 | `cases/vi/unicode-pilot.toml` |
| Chinese | `tests/test_zh.py` | 3 | `cases/zh/unicode-pilot.toml` |

Total: 72 records. Swedish unit labels have a separate nine-case batch in `unit-output-v1.md`. Locale-alias normalization assertions remain Python API tests. Registry and unit metadata loops, plus broader script-specific unit matrices, remain Python-only to avoid treating samples as full linguistic inventories.
