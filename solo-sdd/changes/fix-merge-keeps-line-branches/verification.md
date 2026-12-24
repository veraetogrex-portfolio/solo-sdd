## Live Scenario

1. `/usr/bin/python3 tests/stands/delivery-branches.py`: the real `global/sdd_pr.py` and git with a bare repository as the remote, only `gh` faked. After the toy change and the promotion steps `merge` of the promotion PR `dev` → `staging` under `delivery.merge-by: agent` prints `branch dev kept: a line branch`, and `git ls-remote` still names `refs/heads/dev`; the branch `change/toy` is gone from the remote. The last line is `stand: <n> of <n> steps passed`. On the code of `d9470ff` the new step fails.

2. `grep -c 'line branch' docs/settings.md` prints `1`: the `delivery.delete-branch` row names the branches a merge never deletes.

## Needs

none

## Fallback

A promotion PR on GitHub itself is not merged: the stand's fake `gh` deletes the ref in a real bare repository, as the API request would.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- A list of kept branches, not a list of deletable prefixes: `/ship` merges branches of any name, and they are deleted today.
- No `origin/HEAD` in the main folder (`git init` with `remote add` makes none): its current branch counts as the default one, as `sdd-dispatch-plan.py` takes it; rejected: protecting only the settings' branches, which could delete the default branch.
- The stale stand is repaired here, since it is this change's live scenario: only its config line changes, every present step keeps its check.
