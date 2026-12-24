## 1. Implementation

- [ ] 1.1 Rows in `tests/test_sdd_pr.py` (the delete and compare paths for `fix#2`) and `tests/test_sdd_dispatch.py` (human merge with a dirty `MAIN`). They fail on the current code: `python3 tests/test_sdd_pr.py`
- [ ] 1.2 Quote the branch names in `global/sdd_pr.py` and move the human merge check of `land-local` before the clean check in `global/sdd_dispatch.py`; `python3 tests/test_sdd_pr.py` and `python3 tests/test_sdd_dispatch.py` pass

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-pr-tool-edges` and archive the change with `solo-sdd archive fix-pr-tool-edges --yes`
