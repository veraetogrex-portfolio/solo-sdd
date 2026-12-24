## 1. Implementation

- [ ] 1.1 Rows in `tests/test_sdd_worktree.py` for the four requirements, one per reproduction item. They fail on the current code: `python3 tests/test_sdd_worktree.py`
- [ ] 1.2 Print `deleted 0` for a kept archived folder and skip a symlinked artifact in `transport` and `refresh` with a stderr line, in `global/sdd_worktree.py`; the rows of items 1 and 2 pass
- [ ] 1.3 Name an `AGENTS.md` that cannot be opened with its reason on stderr in `global/sdd_worktree.py`; `python3 tests/test_sdd_worktree.py` passes

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-worktree-transport-edges` and archive the change with `solo-sdd archive fix-worktree-transport-edges --yes`
