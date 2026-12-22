---
schema_version: 2
object_type: release_entry
versioning:
  schema_version: 1
  revision: 1
entry_id: entry-0002
release_version: v0.2.17
kind: added
summary:
  Added an optional Lexhint benchmark for evaluating English initialism policies
  against a local dictionary
status: accepted
audience: null
scopes: []
source_refs:
  - git:ce0772bb6fc82f56b99634f9869c27b051e6f9a8
paths:
  - benchmark/README.md
  - benchmark/expected_initialisms.json
  - benchmark/initialisms.py
  - pyproject.toml
  - tests/test_lexhint_initialism_benchmark.py
issues: []
prs: []
sources:
  - git:ce0772bb6fc82f56b99634f9869c27b051e6f9a8
contributors:
  - "@holgern"
breaking: false
internal: false
order: 2
---
