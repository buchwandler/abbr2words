---
schema_version: 2
object_type: release_entry
versioning:
  schema_version: 1
  revision: 1
entry_id: entry-0001
release_version: v0.2.17
kind: fixed
summary:
  Fixed expansion of English ID and IDs as spoken letters, including possessive
  forms
status: accepted
audience: null
scopes: []
source_refs:
  - git:c4ab50b4bc7cfff37d858b058d6f8ae93b043f90
paths:
  - .ledger/conceptledger/.ledger-project.toml
  - .ledger/conceptledger/config.toml
  - .ledger/ledger.toml
  - .ledger/planledger/.ledger-project.toml
  - .ledger/planledger/config.toml
  - README.md
  - abbr2words/languages/en.py
  - examples/abbreviations.py
  - tests/data/registries/en.json
  - tests/data/registries/en_GB.json
  - tests/data/registries/en_IN.json
  - tests/data/registries/en_NG.json
  - tests/data/registries/en_US.json
  - tests/data/registries/index.json
  - tests/test_initialisms.py
  - tests/test_pykokoro_example_regressions.py
issues: []
prs: []
sources:
  - git:c4ab50b4bc7cfff37d858b058d6f8ae93b043f90
contributors:
  - "@holgern"
breaking: false
internal: false
order: 1
---
