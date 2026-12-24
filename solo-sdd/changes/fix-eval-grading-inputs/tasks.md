## 1. Implementation

- [ ] 1.1 A row in `tests/test_sdd_eval.py` for Requirement Oracle tests and comparison: the run edits the copy's `Tests` row and `.sdd-eval`; `compare` runs the recorded command. It fails on the current code: `python3 tests/test_sdd_eval.py`
- [ ] 1.2 Record the test command and the oracle meta outside the copy at setup and read them in `compare` of `global/sdd_eval.py`; `python3 tests/test_sdd_eval.py` passes

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-eval-grading-inputs` and archive the change with `solo-sdd archive fix-eval-grading-inputs --yes`
