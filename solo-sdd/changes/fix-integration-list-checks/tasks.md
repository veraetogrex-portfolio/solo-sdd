## 1. Implementation

- [ ] 1.1 Requirements The list is changed through one path and Rules of a broken integration stay: a row per scenario in `tests/test_integrations.py` and `tests/test_integration_rules.py`, failing on the current code; if the last scenario already holds, its row stays as a guard and `verification.md` says so; a property test named after The list is changed through one path: after any sequence of `config set`, `config unset`, `enable` and `disable` a refused call leaves every byte, an accepted one leaves the section of each listed name that has a folder and no other, shown to fail on a mutant that writes the list without the rules section; proven by `/usr/bin/python3 tests/test_integrations.py` and `/usr/bin/python3 tests/test_integration_rules.py`, both `OK`
- [ ] 1.2 One function that changes the list, called by the four callers, and the missing folder read as broken by `init`; `tests/stands/integration-contract.py` writes its stale name into `solo-sdd/config` directly, proven by its last line `integration-contract: 6 of 6 checks passed`; every existing assertion kept, save the models of `test_integrations_command_property` and `test_bundled_default_state_property` for `enable` while the list holds a name in no source: exit 1 and unchanged lists instead of 0 by the MODIFIED requirement Rules of a broken integration stay; proven by the two files and `/usr/bin/python3 tests/test_settings.py`
- [ ] 1.3 The stand `tests/stands/integration-list.py`, which removes its folders itself; proven by its last line `integration-list: <n> of <n> checks passed`

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-integration-list-checks` and archive the change with `solo-sdd archive fix-integration-list-checks --yes`
