## 1. Implementation

- [ ] 1.1 Rows for the scenarios in `tests/test_process_format.py`, and a Hypothesis test named after Comments in a spec (`max_examples` 200, no process per example) that compares what `validate` counts with what `archive` writes; they fail on the current code: `python3 tests/test_process_format.py`
- [ ] 1.2 In `solo_sdd/process_format.py` the one reader of a document without comments for deltas and main specs; `python3 tests/test_process_format.py` and `python3 -m solo_sdd validate --all` pass

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-commented-delta` and archive the change with `solo-sdd archive fix-commented-delta --yes`
