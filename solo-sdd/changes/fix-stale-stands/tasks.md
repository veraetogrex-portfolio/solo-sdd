## 1. Implementation

- [x] 1.1 Requirement Stands pass on the tree that keeps them: repair `test-run-budget.py`, `test-growth-brake.py`, `plan-commit-branch.py`, `integration-points.py` and `plan-map-stand.py`; the first two take the previous texts from the fixture `tests/stands/previous-texts/` (5221334 and 157cf51 are reachable only from old local branches); proven by running each, also in a fresh single-branch clone of the branch, and once in a copy without one of its texts; no check is dropped or loosened: one that fails because the product is wrong stays and goes into Decisions Without Owner
- [x] 1.2 The same requirement and the same rule on failing checks: repair `rules-opt-in.py`, `skill-compaction-budget.py` and `ship-land.py`, proven by running each, also in that clone; delete `change-format.py` with the table of its checks and the tests that hold them in `verification.md`, a check no test holds going into an existing test first; no file outside this change names it, proven by `git grep -l change-format.py -- . ':!solo-sdd/changes'` with no output

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-stale-stands` and archive the change with `solo-sdd archive fix-stale-stands --yes`
