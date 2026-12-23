## Live Scenario

1. Start 2 x `sysctl -n hw.ncpu` busy processes, each `python3 -c "while True: pass"`, as one managed background task; `ps -A -o pcpu=,cputime=,command=` shows each in state R with its CPU time growing between two reads.
2. Under that load run `/usr/bin/python3 tests/run.py --jobs 5 tests/test_process_guard.py tests/test_owner_shell_stand.py tests/test_integration_run.py tests/test_sdd_pr.py tests/test_shared_duty_stand.py tests/test_sdd_dispatch.py tests/test_update_check.py tests/test_sdd_worktree.py tests/test_runner.py`: `files: 9, failed: 0`.
3. Under that load, from `tests/`, `SOLO_SDD_TESTS=release /usr/bin/python3 ../solo-sdd/changes/cpu-bounds-remaining-tests/bounds.py 2 test_shared_duty_stand.Grader.test_long_marker_run_is_read_fast test_sdd_dispatch.AcceptTest.test_command_timeouts_a_child_keeps_the_output_open test_update_check.VersionCheck.test_timeout_is_the_whole_request test_update_check.UpdateFromMenu.test_cursor_and_doctor_while_the_check_runs test_sdd_worktree.CommandAfterRefreshTests.test_timeout test_runner.OneTestCommand.test_files_run_in_parallel_up_to_jobs test_runner.WorkBoundsInCpuTime.test_work_bounds_in_cpu_time` prints each value under its bound (over it for the `assertGreater`/`assertGreaterEqual` rows) and `ok` for each test: the moved bound in CPU seconds under 1 s; the kept wall bounds in loaded wall seconds under 10 (dispatch), 0.8 and 1 (update check), 8 (worktree), 3.6 and at least 4.0 (parallel run), over 10 (release row). Every value goes into `Result`.
4. In the temporary worktree of task 1.3, whose `read` rescans the rest of the text once per four characters, `/usr/bin/python3 -m unittest test_shared_duty_stand.Grader.test_long_marker_run_is_read_fast` from its `tests/` fails with `AssertionError: <n> not less than 1`, n between 2 and 20 CPU seconds; then the worktree is removed.
5. Stop the busy processes by their task id; `ps` shows none left.

## Needs

none

## Fallback

none needed

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: Live step 2 ran five of the nine files the Load scenario names → it runs all nine — the modified scenario covers them all (judge J1).
- analyze: the runner of step 3 had no path → `bounds.py` in the change folder, with the eight bounds it prints listed (judge J2).
- analyze: what this change does when a kept wall bound fails under load (judge J3) → that bound gets a `Not Verified` line and a new change, stays on wall time, and this change still archives; a moved CPU bound that fails stops the change — the scenario A kept wall bound under load already sends such a bound to a new change.
- analyze repeat: the release row's bound proves the load itself, which the requirement did not name (A1) → added to the kept kinds; the mutant range raised to 20 s for a loaded run (A2); task 1.2 also checks the four files unedited by `git diff` (A3).
- analyze: kept LOW, not fixed → Source quotes the launching session's task, as no owner words exist for it (J9); the mutant's n now has a range (J12).

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
