## Live Scenario

1. `/usr/bin/python3 tests/stands/owner-gate-names.py` runs the real `sdd_dispatch.py land-local`, `sdd_pr.py` and `sdd_worktree.py` with real git in temporary repositories without a remote, once with the scripts of the pinned base 2938c60 and once with this tree's: on the base `land-local` merges a branch that adds `Secret/new.md` past `secret/**` and a branch that commits `solo-sdd` as a link to `docs/set`; on this tree both give code 8 naming the path as spelled, the main branch stays on its commit, and a branch that changes only `README.md` is merged with code 0. One run does both and each check has its own line; the last line is `<n> of <n> checks passed` with both numbers equal, where the checks of the base expect the merge.
2. `/usr/bin/python3 tests/test_sdd_pr.py` passes: it holds one row per scenario of the two requirements, named after it.

## Needs

none

## Fallback

none needed: the stand uses only local git.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
- Both holes are one change: one function compares the names, and two changes would edit the same lines.
- Letter case is dropped on every system, not only on a case-insensitive disk: the merge is asked on one machine and pulled on another; the cost is a question to the owner for a real pair of names that differ only in case.
- analyze (3 `Attack:`, planning, 2026-12-26; the judge runs at step 4a of `spec-next`): hits reported by the protected name, no hostile-name rows, the form not named, the checklist clause without a scenario, "folders above" unclear, a scenario path outside its folder, the interpreter -> fixed in the artifacts.
- analyze: the main requirement Owner-only paths gate stays as it is -> its wildcards keep their meaning; the two ADDED requirements say what counts as the same path, and `land-local` follows by its reference to `pr-tool`.
- analyze: more questions to the owner against the intent -> the owner asked to close these holes; a question comes only for a path spelled like a protected one.
