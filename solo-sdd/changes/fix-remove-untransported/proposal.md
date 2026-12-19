# Proposal

## Why

After a merge, `sdd-worktree.py remove` deletes the worktree with every individually ignored file in it, including the files `transport` has just named as "not transported" because they differ from `MAIN`. The owner gets the file names in the report, but their worktree content is already gone.

Reproduction (2026-12-12, macOS, git 2.34.1, `global/sdd_worktree.py` of main 069a8d5): a repository ignoring `.env`, `MAIN/.env` = `A=1`; `git worktree add ../w2 -b change/y`, `sdd_worktree.py setup`; `WORKTREE/.env` = `C=3`; `transport` → `not transported: .env`, code 0; `remove` → `worktree removed`, code 0 → expected: the `C=3` copy is kept somewhere the owner can reach → got: `../w2` is gone with it, `MAIN/.env` is `A=1`, no copy anywhere.

Cause: `remove` (`global/sdd_worktree.py:1041`) checks only `git status --porcelain` (`:1043`), which does not list ignored files, then runs `git worktree remove` without `--force` (`:1052`), which removes ignored files without asking (checked above on a plain repository: rc 0, the worktree's `.env` lost). `transport` already finds these files (`not_carried`, `:669`) but only prints them. Both `land-local` (`global/sdd_dispatch.py:609`) and `sdd-pr.py land` (`global/sdd_pr.py:1249`) run `remove` right after `transport` succeeds.

Found while checking Superpowers 7.1.0 (2026-12-11), which stopped its agent from deleting uncommitted and git-ignored files when it cleans up a worktree (its #2706, #2207: in their tests the agent deleted uncommitted notes in 24 of 24 runs on 7.0.2).

## What Changes

- Before deleting anything, `sdd-worktree.py remove` copies every file `transport` would name as "not transported", with its mode bits, into `<git common dir>/sdd-kept/<WORKTREE name>-<HEAD 12 hex>/<path>` and prints `kept: <folder>: <files>`; a failed copy or an unreadable list deletes nothing and ends with code 1; a repeated `remove` reuses the folder.
- `sdd-pr.py land` prints the `kept:` line of `remove` (as it already prints the `not transported:` line), also when `remove` then fails, and takes the code 7 reason from stderr; `land-local` already prints every line of `remove`.
- The `spec-dispatch` report carries the `kept:` line next to the `not transported:` line, so the owner gets the path of the copies.

## Capabilities

### New Capabilities

### Modified Capabilities
- `worktree-env`: requirement Worktree removal names the kept copies; new requirements Untransported copies kept and Kept copy failure.
- `pr-tool`: new requirement Land passes the kept line (also when `remove` then fails).
- `spec-dispatch`: new requirement Kept line in the report.

## Impact

- `global/sdd_worktree.py`
- `global/sdd_pr.py`
- `skills/spec-dispatch/merge.md`
- `skills/spec-dispatch/report.md`
- `tests/test_sdd_worktree.py`
- `tests/test_sdd_pr.py`

## Out of Scope

- Ignored files that exist only in `WORKTREE` (build output, caches, logs): they are deleted as before; `transport` does not name them either.
- `discard`: it removes a worktree only right after a failed `setup`, its files are prepare output by design (requirement Discard result).
- Cleaning `sdd-kept/`: the copies stay until the owner deletes them.
- A refusal of `remove` instead of a copy: it would block every cleanup in projects whose build writes ignored files that differ (`tsconfig.tsbuildinfo`, scenario of worktree-env).

## Depends On

none

## Source

The owner, in the weekly competitor review task (translated from Russian): "Whatever is better than what we have now, add it to the changes, or what you consider better in terms of functionality." The finding: Superpowers 7.1.0 release notes of 2026-12-11 (Finishing a Development Branch, #2706, #2207), checked against `global/sdd_worktree.py`, `global/sdd_dispatch.py` and `global/sdd_pr.py` on main 069a8d5 with the reproduction above, 2026-12-12.
