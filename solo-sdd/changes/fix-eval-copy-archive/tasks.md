## 1. Implementation

- [ ] 1.1 Rows in `tests/test_sdd_eval.py` with a project that tracks its tree, for both scenarios and the repeated setup; they fail on the current code: `python3 tests/test_sdd_eval.py`. The row of the repeated setup draws the archive and the open changes with Hypothesis (`max_examples` through `marks.examples`)
- [ ] 1.2 In `build_copy` of `global/sdd_eval.py` the other changes leave the copy so that git shows no deletion and `HEAD` stays the same between runs; the test file passes

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-eval-copy-archive` and archive the change with `solo-sdd archive fix-eval-copy-archive --yes`
