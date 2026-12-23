## 1. Implementation

- [ ] 1.1 Move the bound of `test_long_marker_run_is_read_fast` in `tests/test_shared_duty_stand.py` to `cpu()`, keeping its assertion and 1 s; `tests/affected.json` lists the file under `tests/cpu_clock.py`; proof: `grep -c monotonic tests/test_shared_duty_stand.py` prints 0, `/usr/bin/python3 tests/run.py --jobs 5 tests/test_shared_duty_stand.py tests/test_runner.py` passes, and `/usr/bin/python3 tests/run.py --jobs 5 --affected tests/cpu_clock.py` runs `tests/test_shared_duty_stand.py`
- [ ] 1.2 Leave the timeout, wait and parallel-run bounds on `time.monotonic()`; proof: `grep -c "time.monotonic()"` prints 2 for `tests/test_sdd_dispatch.py`, 4 for `tests/test_update_check.py`, 2 for `tests/test_sdd_worktree.py` and 6 for `tests/test_runner.py`, and `git diff --quiet b5739e7c -- tests/test_sdd_dispatch.py tests/test_update_check.py tests/test_sdd_worktree.py tests/test_runner.py` exits 0
- [ ] 1.3 Prove the bound still catches super-linear work: in a temporary worktree (`git worktree add --detach "${TMPDIR:-/tmp}/wt-cpu-shared-duty" HEAD`, its base hash in `Result`) into which the edited `tests/test_shared_duty_stand.py` is copied, `read` of `tests/stands/shared-duty.py` rescans the rest of the text once per four characters (`text.count("~", i)` for `i` in `range(0, len(text), 4)`), and `test_long_marker_run_is_read_fast` fails on its 1 s `cpu()` bound; the worktree is removed after; proof: the failing assert line and its CPU seconds in `Result`

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate cpu-bounds-remaining-tests` and archive the change with `solo-sdd archive cpu-bounds-remaining-tests --yes`
