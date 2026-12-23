# Proposal

## Why

Change fix-load-timing (merged 2026-12-23) moved the work bounds of `tests/test_work_hooks.py` to CPU time, and its review named the wall-clock work bounds left in other files: two 1 s bounds on `pg.forbidden` of long lines in `tests/test_process_guard.py`, the 1 s bound on `stand.prepare` of a 60 KB answer in `tests/test_owner_shell_stand.py`, and the 2 s and 20 s bounds of `test_hostile_bodies` and `test_hostile_reviews` in `tests/test_sdd_pr.py`. On this Mac other sessions load the cores, wall time grows with their load and these bounds fail on code that is fine. Measured quiet here on 2026-12-23, in that order: 0.009 s, 0.009 s, under 0.001 s, 0.007 s and 0.67 s of CPU, so the bounds stand 110, 110, over 1000, 280 and 30 times over them (the command and output are recorded in `verification.md` Result, Live step 4).

## What Changes

- The five work bounds read `cpu()` of `tests/cpu_clock.py`; each keeps its number, 30 to over 1000 times its quiet slowest row.
- The bounds that test a real timeout or a kill stay on wall time: the background job killed when the shell ends in `tests/test_owner_shell_stand.py`; the child past the timeout, children left by a finished command, the pipe held from outside the group and the output over a megabyte in `tests/test_integration_run.py`; the stuck-limit wait of `tests/test_sdd_pr.py`. CPU time would not see a sleeping child the code failed to kill; the import comment of each file that reads both clocks says so.
- `hooks-tests` gets a requirement for these files.
- `tests/affected.json` lists the three new importers under `tests/cpu_clock.py`, so `tests/run.py --affected tests/cpu_clock.py` runs them.

## Capabilities

### New Capabilities

### Modified Capabilities
- `hooks-tests`: ADDED requirement Work bounds of the other tests in CPU time.

## Impact

`tests/test_process_guard.py`, `tests/test_owner_shell_stand.py`, `tests/test_sdd_pr.py`, `tests/affected.json`, `solo-sdd/specs/hooks-tests/spec.md`

## Out of Scope

- Wall-clock bounds in files the request did not name: `tests/test_shared_duty_stand.py`, `tests/test_sdd_dispatch.py`, `tests/test_update_check.py`, `tests/test_sdd_worktree.py`, `tests/test_runner.py`.
- `tests/test_integration_run.py` is read and sorted, but all its bounds are timeout or kill tests, so it is not edited.

## Depends On

none

## Source

"In the solo-sdd repository, work bounds outside `tests/test_work_hooks.py` still read the wall clock and fail when other sessions load the machine: `tests/test_process_guard.py` (two 1 s bounds on `pg.forbidden` of long lines, around lines 286 and 310) and other `time.monotonic()` bounds in `tests/test_owner_shell_stand.py`, `tests/test_integration_run.py` and `tests/test_sdd_pr.py`. Sort each into a work bound (guards against super-linear work: move it to `tests/cpu_clock.py`'s `cpu()`, with the bound at least 2.5 times its quiet slowest row, measured here) or a real timeout or kill test (stays wall time)." (task from the session fix-the-claude-version, 2026-12-23)
