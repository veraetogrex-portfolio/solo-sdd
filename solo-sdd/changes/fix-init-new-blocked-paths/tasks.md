## 1. Implementation

- [ ] 1.1 Tests named after the three requirements in `tests/test_init.py` and `tests/test_process_cli.py`, rows of tables, failing on the current code
- [ ] 1.2 The fix in `solo_sdd/init.py` and `solo_sdd/process_cli.py`; proven by those tests and by the existing link tests with every assertion kept
- [ ] 1.3 The stand `tests/stands/blocked-paths.py`; proven by its run on the tree and on 866ff28

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-init-new-blocked-paths` and archive the change with `solo-sdd archive fix-init-new-blocked-paths --yes`
