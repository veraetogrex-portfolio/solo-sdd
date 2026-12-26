## 1. Implementation

- [ ] 1.1 Requirement Replay copy without the later history: a property-based test (Hypothesis, `max_examples=15`: each example makes a repository) over history shapes (a merge commit, a side branch, the oracle below the tip of main), which fails on the old `clone` with `checkout -B`; proven by `/usr/bin/python3 tests/test_sdd_eval.py`
- [ ] 1.2 The copy made so that later objects never enter it (a fetch of the base commit alone into a new repository, never a clone by local path, which takes the whole object store); every existing assertion kept; proven by the same file
- [ ] 1.3 The stand `tests/stands/eval-copy-history.py`, which removes its folders itself; proven by its last line

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-eval-copy-reflog` and archive the change with `solo-sdd archive fix-eval-copy-reflog --yes`
