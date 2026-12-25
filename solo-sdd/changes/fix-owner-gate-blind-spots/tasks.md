## 1. Implementation

- [ ] 1.1 Rows for every scenario in `tests/test_sdd_worktree.py`, `tests/test_sdd_pr.py` and `tests/test_sdd_dispatch.py`, with a link loop and a link to a file; they fail on the current code: `python3 tests/test_sdd_worktree.py`
- [ ] 1.2 In `global/sdd_worktree.py` one question about links for both sides, which `plan`, `transport` and `refresh` ask; in `global/sdd_pr.py` the count beside every use of the file list; the three test files pass
- [ ] 1.3 The stand `tests/stands/owner-gate-links.py`, which removes its folders itself; it prints every check passed

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-owner-gate-blind-spots` and archive the change with `solo-sdd archive fix-owner-gate-blind-spots --yes`
