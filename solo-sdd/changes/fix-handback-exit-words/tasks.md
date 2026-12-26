## 1. Implementation

- [ ] 1.1 Rows of the existing test of `exit_zero` in `tests/test_work_hooks.py` for each scenario, a row with 200,000 opening brackets under the 5 s CPU bound of the row with spaces, and its property test drawing the new words too (its example count stays as in the test), failing on the current code
- [ ] 1.2 The fix of `EXIT_FORM`, `EXIT_BAD` and the message in `global/work_hooks.py`; proven by those tests
- [ ] 1.3 The stand `tests/stands/exit-words.py`; proven by its run on the tree and on 866ff28

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-handback-exit-words` and archive the change with `solo-sdd archive fix-handback-exit-words --yes`
