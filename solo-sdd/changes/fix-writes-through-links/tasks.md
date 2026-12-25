## 1. Implementation

- [ ] 1.1 Rows for every scenario in `tests/test_process_cli.py`, `tests/test_init.py` and `tests/test_cli.py`, with a link loop, a broken link and a link to a folder; they fail on the current code: `python3 tests/test_process_cli.py`
- [ ] 1.2 One function for the check of the real path, and a new temporary file for every such write, in `solo_sdd/process_cli.py`, `solo_sdd/init.py`, `solo_sdd/cli.py` and, when shared, `solo_sdd/layout.py`; the three test files pass
- [ ] 1.3 The stand `tests/stands/writes-through-links.py`, which removes its folders itself, and the refusal in `docs/cli.md`; it prints every check passed

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-writes-through-links` and archive the change with `solo-sdd archive fix-writes-through-links --yes`
