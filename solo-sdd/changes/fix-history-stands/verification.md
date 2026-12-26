## Live Scenario

1. For each deleted stand, a table in Result: its check, and the test that holds it or why it was only about the finished change; `git grep -l stands/<name>.py -- . ':!solo-sdd/changes'` prints nothing for its name.
2. Each kept stand exits 0 on the branch and in a fresh clone made with `git clone --no-local --single-branch`, for example `/usr/bin/python3 tests/stands/vendor-to-integrations.py`.
3. `/usr/bin/python3 tests/run.py --jobs 3 --failed` has nothing red after the suite, and `git log --oneline -1 <commit>` succeeds in that clone for every commit a kept stand of the five names.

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
