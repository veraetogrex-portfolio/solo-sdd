# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: (1) when the only change in `WORKTREE` is an archived folder deleted there, `sdd-worktree.py transport` prints `transported: nothing changed`, not `deleted 0`; (2) an artifact that is a symlink in `WORKTREE` is treated as deleted by `transport` (and `MAIN`'s copy dropped) while `refresh` writes through it; (3) an `AGENTS.md` that cannot be opened is read as absent with no reason on stderr; (4) the individually ignored files exclude the `worktree.links` folders, while the spec names `node_modules` and `.venv`.

Cause: (1) `global/sdd_worktree.py:843-844` skips the archived folder, then `:977-979` print the nothing-changed line; (2) `files_under` (`:687`) skips links, so `plan` (`:858-862`) drops `MAIN`'s copy, and `refresh` (`:909-945`) writes without a symlink check; (3) `section` (`:602-605`) reads an `OSError` as absent; (4) `loose_ignored` (`:666-667`) and `under_link` follow `worktree.links` (the spec text lags the setting).

## What Changes

- `transport` prints `transported: copied 0, merged 0, deleted 0` when all it did was keep an archived folder deleted in `WORKTREE`.
- An artifact that is a symlink in `WORKTREE`, or lies under a symlinked folder there, is skipped by `transport`, `plan` and `refresh` alike, named on stderr, never deleted in `MAIN` nor written through; `transport` also names it in the `not transported:` line.
- An `AGENTS.md` that cannot be opened is named on stderr with its reason: `setup`, `refresh`, `plan` and `transport` stop with code 1, `remove` goes on by the setup record. So `land` and `land-local`, whose owner check runs `plan`, merge nothing then.
- `sdd-pr.py ship` and `land` pass on the stderr of a successful `refresh`, `transport` and `remove`.
- The spec of the individually ignored files names the `worktree.links` folders.

## Capabilities

### New Capabilities

### Modified Capabilities
- `worktree-env`: Transport result line, Symlinked artifacts, Unopenable AGENTS.md, Kept list without settings, Individually ignored files
- `pr-tool`: Worktree script messages, Owner check of the head item and carried files

## Impact

`global/sdd_worktree.py`, `global/sdd_pr.py`, `tests/test_sdd_worktree.py`, `tests/test_sdd_pr.py`, `tests/test_sdd_dispatch.py`, `tests/stands/worktree_edges.py`

## Out of Scope

- Writes of an agent outside the worktree: the hooks' scope.
- The owner check of carried files, which reads `sdd-worktree.py plan`: done by `fix-owner-gate-paths` (archived).
- An artifact that is a symlink in `MAIN`: behaviour unchanged, the owner's own link.
- The settings block copied from `solo_sdd/settings.py`: unchanged, `section` checks `AGENTS.md` before calling it; edits of that block belong to the open changes `fix-settings-command-edges` and `fix-hook-settings-copy`.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
