# Tasks

## 1. Fix

- [ ] 1.1 **Requirements Unreadable files refused before the first write and Two files of init in one**: rows of every scenario in the stand `tests/stands/init-refusals.py`, each comparing the list of files before and after, failing on the current code except Global rules and A config of its own through a link, which are rows that stay
- [ ] 1.2 One check before the first write reads the files through the readers that later change them (`rules_state`, the block reader of `cli.py`); the comparison of links takes existing targets by `samefile`. The assertion of the broken block in `tests/test_init.py` changes by the MODIFIED scenario

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-init-late-refusals` and archive the change with `solo-sdd archive fix-init-late-refusals --yes`
