## 1. Implementation

- [ ] 1.1 Requirement Stands pass on the tree that keeps them: repair or delete `test-run-budget.py`, `test-growth-brake.py`, `plan-commit-branch.py` and `plan-map-stand.py`; the first two take the previous texts from a fixture or a base in the history of main (5221334 and 157cf51 are reachable only from old local branches); proven by running each, also in a fresh single-branch clone of the branch, and once in a copy without one of its texts
- [ ] 1.2 The same for `rules-opt-in.py`, `change-format.py` and `ship-land.py`; proven by running each; `tests/affected.json` and the documents that name a deleted stand are updated, proven by `/usr/bin/python3 tests/test_readme.py`

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-stale-stands` and archive the change with `solo-sdd archive fix-stale-stands --yes`
