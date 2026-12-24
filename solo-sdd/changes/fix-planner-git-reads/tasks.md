## 1. Implementation

- [ ] 1.1 Rows in `tests/test_sdd_dispatch_plan.py` for Requirement Uncommitted change artifacts: an unpushed change in `pr` mode, and a git that exits 128 in each of the four readers. They fail on the current code: `python3 tests/test_sdd_dispatch_plan.py`
- [ ] 1.2 Wait an unpushed change in `pr` mode and read a failed git call as a waiting reason in `global/sdd_dispatch_plan.py`; `python3 tests/test_sdd_dispatch_plan.py` passes

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-planner-git-reads` and archive the change with `solo-sdd archive fix-planner-git-reads --yes`
