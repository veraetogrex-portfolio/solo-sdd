## 1. Implementation

- [ ] 1.1 Requirements Record keyed by the files that run, Record reuse and Result recorded by tree: a row per scenario in `tests/test_integration_run.py`; the first two fail on the current code; proven by `/usr/bin/python3 tests/test_integration_run.py`
- [ ] 1.2 The key and the reuse condition in `solo_sdd/integration_run.py`; links in the folder are hashed as links, never followed; every existing assertion kept; proven by the same file
- [ ] 1.3 The stand `tests/stands/integration-reuse.py`, which removes its folders itself; proven by its last line

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-integration-record-reuse` and archive the change with `solo-sdd archive fix-integration-record-reuse --yes`
