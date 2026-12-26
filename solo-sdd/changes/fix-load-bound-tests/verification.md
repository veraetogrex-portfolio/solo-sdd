## Live Scenario

1. `/usr/bin/python3 tests/stands/load-bounds.py`: starts four busy processes per core at normal priority, sees each of them spinning, runs the parallel test of `tests/test_runner.py`, the tests with the hang guard and the timeout tests of `tests/test_sdd_dispatch.py`, stops its own processes and prints the load average it reached and one line per test with its wall seconds; the last line is `<n> of <n> tests passed under load`, exit 0. The parallel test of 866ff28 is run in the same load and its result is recorded, whichever it is.
2. The two mutations of the runner each make the parallel test fail, and the guard made to repeat its scan once per character fails the test beside a hang guard; each mutation runs in a copy of the tree.

## Needs

none

## Fallback

none needed.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply. -->
