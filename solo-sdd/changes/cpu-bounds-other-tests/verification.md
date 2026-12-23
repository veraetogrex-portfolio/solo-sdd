## Live Scenario

1. Start 2 x `sysctl -n hw.ncpu` busy processes, each `python3 -c "while True: pass"`, as managed background tasks; `ps -A -o pcpu=,command=` shows each near 100 % CPU.
2. Under that load run `/usr/bin/python3 tests/run.py --jobs 5 tests/test_process_guard.py tests/test_owner_shell_stand.py tests/test_integration_run.py tests/test_sdd_pr.py`: every file passes.
3. In the temporary worktree of task 1.3, whose `forbidden` rescans the rest of the line three times per character, `/usr/bin/python3 -m unittest test_process_guard.ProcessGuardTests.test_shell_forms_the_text_cut_cannot_read_a_long_line` from its `tests/` fails with `AssertionError: <n> not less than 1`, n a few seconds; then `git worktree remove` it.
4. Record the observed seconds of every kept wall bound under that load and the quiet CPU of every moved bound in Result.
5. Stop the busy processes by their task ids.

## Needs

none

## Fallback

none needed

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- The requirement goes to `hooks-tests`, not `test-runner`: it extends Work bounds in CPU time, which lives there, and `tests/test_process_guard.py` tests a hook.
- The mutant rescans three times per character, not once: one rescan of the 100 KB line costs about 1-1.9 s of CPU, too close to the 1 s bound to prove it.

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
