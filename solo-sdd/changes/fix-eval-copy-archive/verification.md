## Live Scenario

1. `/usr/bin/python3 tests/stands/eval-copy-archive.py`: a temporary project that tracks its archive of finished changes and an open change; `sdd-eval.py setup` runs twice as a person runs it. The stand prints what `solo-sdd/changes/` of the copy and of a worktree made from it holds (the change, and for a change with a dependency that one folder), the deletions `git status --short` names, the commits after the base, whether an archive folder the agent adds is committed, and whether both runs print the same lines; exit 0 when all hold.

## Needs

none

## Fallback

none

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: the mechanism that hides a tracked archive was unnamed -> the copy's sparse checkout names the other changes; rejected: a removal commit (a commit after the base, `HEAD` is no longer the base), plain deletion (shown by `git status`), `skip-worktree` alone (one index only, a new worktree gets the files back).
- analyze: the Live Scenario was a unit-test class -> a stand that runs `sdd-eval.py setup` and reads the copy.
- analyze: the repeated-setup row would pass on the current code -> the property also asserts that the copy holds no other change.
- analyze: files the change's own open folder holds only at the base stayed in the copy, a tracked `CLAIM` included -> the folder is replaced.
- analyze: the neighbouring changes are named as a group in Out of Scope, kept by the judge as LOW, not fixed -> the boundary is clear.
- analyze: a replay of a project that tracks its tree is refused by the plan (`not committed`), and a worktree's own change folder is the base's -> stays unsupported, named in Out of Scope and the README; rejected: a setup commit, `HEAD` would leave the base.
- analyze: the base may track `openspec/` from before the import -> the changes under both roots are hidden.
- The scenario "The archive is in git" also covers a worktree made from the copy: the replayed dispatcher works in worktrees.
