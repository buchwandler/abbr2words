---
schema_version: 2
object_type: release_entry
versioning:
  schema_version: 1
  revision: 1
entry_id: entry-0003
release_version: v0.2.16
kind: added
summary:
  Added foundation registrations for 13 languages with fail-closed abbreviation
  expansion and common unit support
status: accepted
audience: null
scopes: []
source_refs:
  - git:2f3a72882edf72fe95c99fd8b82ce785ed242047
paths:
  - abbr2words/language_data/bundles.py
  - abbr2words/language_data/model.py
  - abbr2words/language_registry.py
  - abbr2words/languages/bg.py
  - abbr2words/languages/el.py
  - abbr2words/languages/et.py
  - abbr2words/languages/eu.py
  - abbr2words/languages/ka.py
  - abbr2words/languages/ku.py
  - abbr2words/languages/lb.py
  - abbr2words/languages/ml.py
  - abbr2words/languages/mr.py
  - abbr2words/languages/ne.py
  - abbr2words/languages/sq.py
  - abbr2words/languages/sw.py
  - abbr2words/languages/ur.py
  - abbr2words/units.py
  - docs/api.md
  - docs/language-coverage.md
  - scripts/generate_language_coverage.py
  - tests/data/registries/bg.json
  - tests/data/registries/el.json
  - tests/data/registries/et.json
  - tests/data/registries/eu.json
  - tests/data/registries/index.json
  - tests/data/registries/ka.json
  - tests/data/registries/ku.json
  - tests/data/registries/lb.json
  - tests/data/registries/ml.json
  - tests/data/registries/mr.json
  - tests/data/registries/ne.json
  - tests/data/registries/sq.json
  - tests/data/registries/sw.json
  - tests/data/registries/ur.json
  - tests/test_api.py
  - tests/test_language_registry.py
  - tests/test_num2words_language_parity.py
  - tests/test_registry_parity.py
  - tests/test_units.py
issues: []
prs: []
sources:
  - git:2f3a72882edf72fe95c99fd8b82ce785ed242047
contributors:
  - "@holgern"
breaking: false
internal: false
order: 3
---
