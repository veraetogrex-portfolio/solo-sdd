## Live Scenario

1. `/usr/bin/python3 tests/stands/run-decisions.py` and each other kept stand exit 0 on the branch and in a fresh clone made with `git clone --no-local --single-branch`; a table of the five with the summary line before and after goes into Result.
2. For each repaired stand, in a copy of the tree without one of the texts it looks for, the stand fails and names the check.
3. For each deleted stand, a table of its checks and the tests that hold them goes into Result, and `git grep -l stands/<name>.py -- . ':!solo-sdd/changes'` prints nothing.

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
