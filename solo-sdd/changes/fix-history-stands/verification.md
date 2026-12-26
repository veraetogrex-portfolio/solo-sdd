## Live Scenario

1. For each deleted stand, a table in Result: its check, and the test that holds it or why it was only about the finished change; `git grep -l stands/<name>.py -- . ':!solo-sdd/changes'` prints nothing for its name.
2. Each kept stand exits 0 on the branch and in a fresh clone of this branch made with `git clone --no-local --single-branch`, within 60 s; Result records the seconds and the load average. No stand kept: the tests the table names pass in that clone, the counter by `/usr/bin/python3 tests/test_shared_repo.py NoCheckLost`.
3. `/usr/bin/python3 tests/run.py --jobs 3 --tier slow` exits 0, the lint of AGENTS.md prints nothing, `/usr/bin/python3 -m solo_sdd validate --all` prints `0 errors`, and `git log --oneline -1 <commit>` succeeds in that clone for every commit a kept stand of the five names.

## Needs

none

## Fallback

none needed.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: the scenario of No check lost names a stand this change deletes, and "equal counts" would forbid adding assertions to edited tests -> a MODIFIED requirement for changes that lower test cost, its scenario on the counter in `tests/test_shared_repo.py`; rejected: keeping the stand only for this scenario, it needs a base commit outside main's history.
