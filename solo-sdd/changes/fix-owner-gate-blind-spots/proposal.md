# Proposal

## Why

Found by the audit of 2026-12-25 at 430a8ad: two ways a change gets past the owner's approval of `delivery.owner-only`. Both security, medium.

1. The transfer after a merge writes through links that stand in the main folder. With `delivery.owner-only: secret/**` and `worktree.paths: notes`, a change commits the link `notes/s` to `../secret`, hides it with `git update-index --skip-worktree` and puts a real folder with `new.md` in its place: `sdd-dispatch.py land-local` answers `transported: copied 1`, and `secret/new.md` is in the main folder; the same file committed directly gives code 8. Expected: a refusal. Cause: `global/sdd_worktree.py:890` and `global/sdd_worktree.py:1040` read and write `MAIN` paths without asking for links, while `global/sdd_worktree.py:699` asks in WORKTREE; the owner check matches the name before the link.
2. `pr_files` in `global/sdd_pr.py:1007` takes the list GitHub gives as whole. The REST answer holds at most 3,000 files, so in a larger pull request an owner-only path can be missing, and `merge` and `land` merge it. Expected: a refusal. Cause: the list is compared with no count.

## What Changes

- `transport` and `plan` refuse a path that is a link, or runs through one, in the main folder; nothing is written.
- `merge`, `land` and the checklists refuse a pull request whose file list is shorter than its count of changed files.

## Capabilities

### New Capabilities

### Modified Capabilities
- `worktree-env`: Links in the main folder (new requirement)
- `pr-tool`: Whole list of changed files (new requirement)

## Impact

`global/sdd_worktree.py`, `global/sdd_pr.py`, `tests/test_sdd_worktree.py`, `tests/test_sdd_pr.py`, `tests/test_sdd_dispatch.py`, `tests/stands/owner-gate-links.py`

## Out of Scope

- Items of `AGENTS.md` that act as settings (P2 of the same audit).
- A repeated `setup` that writes through a symlinked folder.
- A link a branch commits at a path nobody protects: its own name is in the diff the owner check reads, and nothing is written through it any more.
- The other findings of the same audit: the neighbouring changes of this plan take the P1 ones, the P2 and P3 ones wait for a next batch.

## Depends On

none

## Source

"Yes, all 21" (2026-12-25, translated from Russian), answering the agent's question "Shall we fix the important findings of the audit?" about the 21 P1 findings of the audit of 2026-12-25 at commit 430a8ad
