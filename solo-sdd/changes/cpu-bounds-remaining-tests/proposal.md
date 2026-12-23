# Proposal

## Why

Change cpu-bounds-other-tests (merged 2026-12-23) moved the work bounds of four test files to CPU time and named the `time.monotonic()` bounds left in five more: `tests/test_shared_duty_stand.py`, `tests/test_sdd_dispatch.py`, `tests/test_update_check.py`, `tests/test_sdd_worktree.py` and `tests/test_runner.py`. On this Mac other sessions load the cores, and a work bound on wall time fails on code that is fine. Sorted here on 2026-12-23 with `/usr/bin/python3`: one of the eight is a work bound, the 1 s bound of `test_long_marker_run_is_read_fast` on grading three 50,000-character marker runs, 0.020-0.023 s of CPU quiet (43 times under the bound). The other seven test a timeout, a wait or a parallel run and passed under 2 x cores busy processes with wide margins in a measurement before the plan; Live step 3 of `verification.md` measures them again into its Result.

## What Changes

- The bound of `test_long_marker_run_is_read_fast` in `tests/test_shared_duty_stand.py` reads `cpu()` of `tests/cpu_clock.py`; it keeps its 1 s, 43 times its quiet slowest row.
- The bounds that test a timeout, a wait or a parallel run stay on wall time, since CPU time does not see a sleeping child left alive, a thread that waits or files that sleep side by side: the child holding the output open past `SDD_DISPATCH_TIMEOUT` in `tests/test_sdd_dispatch.py`; the whole-request timeout and the Doctor entry that does not wait for the registry thread in `tests/test_update_check.py`; the refresh command stopped at `AFTER_LIMIT` in `tests/test_sdd_worktree.py`; the files run side by side up to `--jobs` and the loaded release row in `tests/test_runner.py`. These files are not edited.
- `hooks-tests` requirement Work bounds of the other tests in CPU time names the five files and the kept wall bounds.
- `tests/affected.json` lists `tests/test_shared_duty_stand.py` under `tests/cpu_clock.py`.

## Capabilities

### New Capabilities

### Modified Capabilities
- `hooks-tests`: MODIFIED requirement Work bounds of the other tests in CPU time.

## Impact

`tests/test_shared_duty_stand.py`, `tests/affected.json`, `solo-sdd/specs/hooks-tests/spec.md`

## Out of Scope

- Tightening any bound: each number stays.
- Wall-clock bounds in test files the request did not name.

## Depends On

none

## Source

"In the solo-sdd repository, sort the remaining `time.monotonic()` bounds into work bounds (move to `cpu()` of `tests/cpu_clock.py`, bound at least 2.5 times the quiet slowest row, measured here with `/usr/bin/python3`) and real timeout, kill or wait tests (stay on wall time) in `tests/test_shared_duty_stand.py` (around line 67), `tests/test_sdd_dispatch.py` (247), `tests/test_update_check.py` (123, 282), `tests/test_sdd_worktree.py` (589) and `tests/test_runner.py` (91-96, 672). Extend the hooks-tests requirement \"Work bounds of the other tests in CPU time\" with these files and add any new importers under `tests/cpu_clock.py` in `tests/affected.json`." (task from the session that started this one, 2026-12-23)
