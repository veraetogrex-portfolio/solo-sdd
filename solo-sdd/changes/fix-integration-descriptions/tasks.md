## 1. Implementation

- [x] 1.1 Rows for every scenario in the four test files; they fail on the current code: `python3 tests/test_integrations.py`, `python3 tests/test_integration_rules.py`, `python3 tests/test_integration_run.py`, `python3 tests/test_work_hooks.py`
- [x] 1.2 The fixes in `solo_sdd/integrations.py`, `solo_sdd/integration_run.py` and `global/work_hooks.py`; the copied blocks written by `scripts/sync_blocks.py`; the hook lists the bundled names from the `integrations/` folder of `_source` in `~/.local/share/solo-sdd/state.json`, never from a typed list; the four test files pass
- [x] 1.3 A step in each of the three stands, and `docs/integrations.md`; the stands print every check passed

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-integration-descriptions` and archive the change with `solo-sdd archive fix-integration-descriptions --yes`
