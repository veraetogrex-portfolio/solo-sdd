# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: (1) when the only change in `WORKTREE` is an archived folder deleted there, `sdd-worktree.py transport` prints `transported: nothing changed`, not `deleted 0`; (2) an artifact that is a symlink in `WORKTREE` is treated as deleted by `transport` (and `MAIN`'s copy dropped) while `refresh` writes through it; (3) an `AGENTS.md` that cannot be opened is read as absent with no reason on stderr; (4) the individually ignored files exclude the `worktree.links` folders, while the spec names `node_modules` and `.venv`.

Cause: (1) `global/sdd_worktree.py:841-842` skips the archived folder, then `:969-971` print the nothing-changed line; (2) `files_under` (`:690`) skips links, `:858-860` drop `MAIN`'s copy, `refresh` (`:917-932`) writes without a regular-file check; (3) `:602-603`, `:454-455`, `:486-487` read an `OSError` as absent; (4) `:663`, `:621-623` follow `worktree.links` (the spec text lags the setting).

## What Changes

- `transport` prints `deleted 0` when it kept an archived folder deleted in `WORKTREE`.
- An artifact that is a symlink is skipped by `transport` and `refresh` alike, named on stderr, never deleted in `MAIN` nor written through.
- An `AGENTS.md` that cannot be opened is named on stderr with its reason.
- The spec of the individually ignored files names the `worktree.links` folders.

## Capabilities

### New Capabilities

### Modified Capabilities
- `worktree-env`: Ignored artifacts transport, Worktree refresh, Kept list without settings, Individually ignored files

## Impact

`global/sdd_worktree.py`, `tests/test_sdd_worktree.py`, `global/sdd_pr.py`

## Out of Scope

- Writes of an agent outside the worktree: the hooks' scope.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
