# Proposal

## Why

Reproduction, 2026-12-24 at `d9470ff`: a team project with `delivery.base: dev`, `delivery.promote: main` and `delivery.merge-by: agent` has the promotion PR `dev` → `main` that `sdd-pr.py promote dev main` opened. `sdd-pr.py merge <url> squash <hash>` merges it and then sends `DELETE repos/<owner>/<repo>/git/refs/heads/dev`. Expected: `dev`, the branch all work merges into, stays. Got: the remote `dev` is deleted, and every open PR into it is closed by GitHub.

Cause: `global/sdd_pr.py:1178` (`cmd_merge`) skips the deletion only for a fork's branch and `delivery.delete-branch: off`; the head branch's role in the project is never looked at. `cmd_land` has the same gap for the local branch when `delivery.branch-prefix` is a prefix of a line branch's name.

## What Changes

- After a merge `sdd-pr.py merge` and `land` never delete a line branch: `delivery.base`, a branch `delivery.promote` names (an entry with `*` at its end covers every branch with that prefix), and the default branch (`origin/HEAD` of the main folder, without it the folder's current branch). `merge` prints `branch <name> kept: a line branch` instead; a change's own branch is deleted as before. The `delivery.delete-branch` row of `docs/settings.md` says so.
- The stand `tests/stands/delivery-branches.py`, which gives 5 of 8 since `mode: team` leaves merges to a person, names `delivery.merge-by: agent` in its config, and gets a step that merges a promotion PR.

## Capabilities

### New Capabilities

### Modified Capabilities
- `pr-tool`: Line branches stay after a merge (added); PR merge (the scenario of the deleted branch names a change's own branch)

## Impact

`global/sdd_pr.py`, `tests/test_sdd_pr.py`, `tests/stands/delivery-branches.py`, `docs/settings.md`

## Out of Scope

- Who may merge a promotion PR: a person by its body and by `delivery.merge-by`, as now.
- `sdd-dispatch.py land-local`, which deletes only the `change/<id>` branch it merged.
- GitHub's own setting "Automatically delete head branches".
- `fix-review-base-self-set`, the other two findings.

## Depends On

none

## Source

"Fix the three holes" (2026-12-24, translated from Russian), answering the report line "a change can swap the base branch and be reviewed by its own rules; the same is possible through the shared git setting `core.bare`; merging `dev` into main deletes the branch `dev` on the server" (translated)
