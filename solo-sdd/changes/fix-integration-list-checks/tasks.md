## 1. Implementation

- [ ] 1.1 Requirements The list is changed through one path and Rules of a broken integration stay: a row per scenario in `tests/test_integrations.py` and `tests/test_integration_rules.py`, failing on the current code; if the last scenario already holds, its row stays as a guard and `verification.md` says so; proven by the two files
- [ ] 1.2 One function that changes the list, called by the four callers, and the missing folder read as broken by `init`; `tests/stands/integration-contract.py` writes its stale name into `solo-sdd/config` directly, proven by its last line; every existing assertion kept; proven by the two files and `/usr/bin/python3 tests/test_settings.py`
- [ ] 1.3 The stand `tests/stands/integration-list.py`, which removes its folders itself; proven by its last line

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-integration-list-checks` and archive the change with `solo-sdd archive fix-integration-list-checks --yes`
