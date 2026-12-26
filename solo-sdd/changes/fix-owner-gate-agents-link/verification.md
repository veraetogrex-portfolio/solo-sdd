## Live Scenario

1. `/usr/bin/python3 tests/stands/owner-gate-agents-link.py`: the real `global/sdd_dispatch.py land-local` with `sdd_pr.py` and `sdd_worktree.py`, real git and no remote, in temporary repositories, one per scenario, with the scripts of 866ff28 and of the tree side by side: the old ones merge the target edit, the `agents.md` and the merged setting, the new ones give code 8; the last line is `<n> of <n> checks passed`, exit 0.
2. `tests/stands/owner-gate-items.py`, `tests/stands/owner-gate-links.py` and `tests/stands/owner-paths.py` still pass.

## Needs

none

## Fallback

none needed.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: "WORKTREE and branch unchanged" cannot hold under `delivery.local-merge: rebase`, which moves both before the merge → they stay as the merge method left them — the rollback of `land-local` has always reset only the main folder
- analyze: the merged file may be the target of a link → the comparison after the merge runs whatever files the change names
