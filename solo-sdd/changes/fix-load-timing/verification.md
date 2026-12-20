## Live Scenario

The reproduction runs the real suite under a load made on purpose. A load helper (`python3 -c` with a `multiprocessing` pool of `2 * os.cpu_count()` workers (the load the requirement Work bounds in CPU time covers) each spinning `while True: pass`, started as a managed background task and stopped by its task id afterwards) keeps every core busy for the run; nothing else is changed.

1. On main before the change, under the load: `/usr/bin/python3 tests/test_work_hooks.py` → at least one of `HistoryGuard.test_forced_push_refused_broken_input_in_an_assignment`, `HistoryGuard.test_forced_push_refused_broken_input`, `SecretFiles.test_environment_dumps_refused_hostile_input`, `SkillShellGuard.test_unreadable_skill_shell_input_refused_hostile_text` fails on its time bound (recorded in Result with the seconds); `uptime` before and after is recorded.
2. On the change branch, under the same load: `/usr/bin/python3 tests/test_work_hooks.py` → `OK`.
3. On the change branch, under the same load: `/usr/bin/python3 tests/run.py --jobs 5 --tier fast` → no line ending `over the 2 s CPU or 30 s wall of the fast tier`, `failed: 0`.
4. On the change branch, under the same load: `/usr/bin/python3 tests/run.py --jobs 5 --tier slow` → `failed: 0`.
4a. On main before the change, under the same load: `/usr/bin/python3 tests/run.py --jobs 5 --tier fast` → the lines `over the 2 s of the fast tier` it prints are recorded in Result as the baseline.
5. With the load stopped: the mutation of the scenario Super-linear work (the guard's parse repeats its scan once per character, in a scratch copy) makes `python3 -m unittest test_work_hooks.HistoryGuard.test_forced_push_refused_broken_input_in_an_assignment` from `tests/` fail on its bound; the copy is removed.

## Needs

none

## Fallback

Not needed: the load is made locally; no paid call.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
