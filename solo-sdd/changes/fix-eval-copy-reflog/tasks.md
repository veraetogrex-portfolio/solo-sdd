## 1. Implementation

- [x] 1.1 Requirement Replay copy without the later history: a property-based test with the requirement name in its name (Hypothesis, `max_examples=marks.examples(15)`: each example makes a repository) over history shapes (a merge commit, a side branch, the oracle below the tip of main, a shallow project, a partial clone, both object formats), which fails on the old `clone` with `checkout -B`; proven by `/usr/bin/python3 tests/test_sdd_eval.py`
- [x] 1.2 The copy made so that later objects never enter it (a fetch of the base commit alone into a new repository, never a clone by local path, which takes the whole object store); every existing assertion kept; proven by the test of 1.1 passing, with `TrackedTreeTests` and `CopyTests` green
- [x] 1.3 The stand `tests/stands/eval-copy-history.py`, which runs `sdd_eval.py setup` and removes its folders itself; proven by its last line `eval-copy-history: <n> of <n> checks passed`

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-eval-copy-reflog` and archive the change with `solo-sdd archive fix-eval-copy-reflog --yes`
