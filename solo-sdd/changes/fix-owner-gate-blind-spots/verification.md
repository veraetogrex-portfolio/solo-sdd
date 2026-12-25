## Live Scenario

1. `/usr/bin/python3 tests/stands/owner-gate-links.py`: in a temporary repository without a remote the change of the first case gives code 8 or 1 from `land-local` and leaves `secret/` as it was; on the pinned base 430a8ad the same steps put `new.md` into `secret/`. The last line is `<n> of <n> checks passed`.
2. `python3 tests/test_sdd_pr.py`: the fake `gh` with 3,000 of 3,001 files gives code 1.

## Needs

A real pull request with more than 3,000 files, to see the cap on GitHub.

## Fallback

The fake `gh` of the tests; the cap itself is in the REST documentation of GitHub ("Responses include a maximum of 3000 files"). The live cap goes to Not Verified.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
