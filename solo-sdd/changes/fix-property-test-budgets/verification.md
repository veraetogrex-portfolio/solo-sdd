## Live Scenario

1. `python3 tests/run.py --jobs 3 --tier slow` passes; the seconds of the eight tests in the `slow` tier before and after are in Result.
2. `python3 tests/test_shared_repo.py`: the check passes on the tree and fails on a copy of a test file with a fixed count put back.
3. The helper on a script that copies a file into itself: `ps` shows no process of it afterwards.

## Needs

none

## Fallback

none

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- The check may need one run of a property test with a counter around process starts; it runs with few examples, so the check stays under a minute.
