## Live Scenario

1. `/usr/bin/python3 tests/stands/load-bounds.py`: starts four busy processes per core at normal priority, sees each of them spinning, runs the parallel test of `tests/test_runner.py` and the two tests with the hang guard (`test_text_in_a_command_that_is_not_plain_long_text_answered_in_time` and `test_secret_file_reads_in_bash_a_long_token_answered_in_time`), stops its own processes and prints the load average it reached and one line per test with its wall seconds; the tests run side by side, and one still running after 480 s of load is cut and counts as failed. The last line is `3 of 3 tests passed under load`, exit 0. In the same load it runs the timeout tests of `tests/test_sdd_dispatch.py` and the parallel test of 866ff28; their results are printed as `recorded` lines and change neither the count nor the exit code.
2. The two mutations of the runner each make the parallel test fail, and the guard made to repeat its scan once per character fails `test_text_in_a_command_that_is_not_plain_long_text_answered_in_time`; each mutation runs in a copy of the tree.
3. The stand is stopped from outside while its load runs (the stop of its background task by id): within 5 s none of its busy processes is left.

## Needs

none

## Fallback

none needed.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: the clock of the recorded intervals was not named → `time.time()` — `time.monotonic()` of `/usr/bin/python3` 3.9 starts near 0 in every process, so intervals of two files could not be compared.
- analyze: the overlap relied on both files starting within one body length → each body waits for the start of the other, at most 60 s with `--jobs 2` and 2 s with `--jobs 1` — a fixed sleep would move the flake, not remove it.
- analyze: it was open whether a red timeout test of `tests/test_sdd_dispatch.py` blocks acceptance → it does not, it is printed as `recorded` and becomes a new change — Out of Scope says so.
- analyze: the cap of 60 s of load per test had no outcome → 480 s, and a cut test counts as failed — the slowest test takes 9.5 s of quiet CPU, over 60 s at five processes per core, so the old cap would end the load before the last rows; with other agents' suites beside the stand it took 194 s.
- analyze: ending the busy processes on an interrupt had no check → step 3 kills the stand and looks for them.
- analyze: "a hook test whose work a CPU bound already limits" also matched the 30 s timeout of `raw` in `test_unreadable_skill_shell_input_refused_hostile_text`, a call outside the measured delta → the requirement names the call the CPU bound measures — that `raw` call answers a short broken input and never timed out.
- analyze: the stand came after the tasks it proves → it is task 1.1 and also runs on the code before the fix.
- Step 3 named SIGKILL → the built-in stop of the background task: the process hook forbids a kill from the shell. Each busy process watches its parent itself, so its end does not depend on the signal.
