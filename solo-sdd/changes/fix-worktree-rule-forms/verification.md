## Live Scenario

1. `/usr/bin/python3 -m unittest tests.test_work_hooks -k RuleForms` from the repository root: exit 0; on the base the test fails on item 1 of section 0 of `global/AGENTS.md` with "not a plain git worktree add".
2. In a scratch clone of any fixture project, from another folder, run the two commands item 1 now names (`cd <fixture>`, then `git worktree add -b x "${TMPDIR:-/tmp}/wt-x" HEAD`) through the deployed hook entry of a temporary home laid out by `solo-sdd install --hooks`: the hook passes both, `git worktree list` shows the copy; `git worktree remove` removes it.

## Needs

none

## Fallback

not needed: nothing outside the repository is used

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
