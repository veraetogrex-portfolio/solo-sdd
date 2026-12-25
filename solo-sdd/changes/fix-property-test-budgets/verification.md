## Live Scenario

1. `python3 tests/run.py --jobs 3 --tier slow` passes; the seconds of the tests named in Why in the `slow` tier before and after are in Result.
2. `/usr/bin/python3 tests/stands/property-budgets.py`: over a copy of the tree it removes itself, the real runner passes `tests/test_sync.py`, fails it naming the test and its count once the fixed count `25` is put back, and the helper runs a script that copies a file into itself, after which `ps` shows no process of its group and the files are within the limit; the last line is `SUMMARY: all steps passed`.

## Needs

none

## Fallback

none

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- Step 4a: twelve changes landed after the plan, so the list of tests was measured again at eb0e3fc: the eight named ones still have a fixed count, and four more property tests and four mutants of properties start processes per example with one (names instead of line numbers in Why).
- The check sits in `tests/run.py`, which already runs every test of every file, instead of a separate test in `tests/test_shared_repo.py` that would run the property tests again: no extra time, no list of candidates to keep, and a property built inside a helper function is seen too. A direct run of one file does not check it, as with the time limit of the fast tier.
- "Per example" is two examples or more and at least a tenth of them: on the tree the tests that start processes do so in 25 to 100 % of the examples, and `test_save_only_edited_lines` in 4 of 202, where a reduced count would lose cases and save nothing.
- A repository is seen by the folder `objects` it needs: a copied repository starts no process, and a bare `.git` folder many tests make as a mark costs nothing.
- The property test of the guard goes to the `slow` tier: 4.1 s of CPU at load 4 to 15 (2.4 s seen by the dispatcher) against the 2 s of the fast tier, and the requirement on tiers puts tests of 1 s or more there. Its count stays: `tests/test_work_hooks.py` is out of Example budgets.
- analyze: a bug fix of six tasks -> five, the lesson went into 1.3; causes got their `file:line`.
- analyze: "a value `marks.examples` returned" did not say by size or by origin -> by origin, a class of its own over `int`: a `20` written by hand is refused.
- analyze: the file size limit had no value -> 1 MiB by default; the drawn guard scripts write a few hundred bytes.
- analyze: a lost record of the check -> there is none to lose: the process of the test file prints the line and ends with code 1 itself, next to the results of its tests.
- analyze: a script that ends in time with a job left behind -> the output is returned, not a timeout raised; the job is ended.
- The stand showed that the file size limit does not hold a file as a whole on macOS: the kernel checks an append by the writer's own offset, so each new process appends past it (1 MiB, then 1.5, 2 and 2.5 MiB after four `cat n >> n` in turn; 1.8 GB in 4 s from three endless loops of them). The requirement now promises what the system gives, a limit for each process and file; the timeout bounds a loop of new processes. Watching the folder's size instead was rejected: deleted files, 13.9 GB of the incident, would not be seen.
- Review round 1: a process forked while the group is killed misses the signal on macOS -> SIGKILL is sent again on every turn of the wait. A start in a strategy and in a state machine is now counted; `multiprocessing` with `spawn` is named in the scenario as not seen, since it raises no audit event and no test uses it. An `objects` folder that was there already no longer counts.
