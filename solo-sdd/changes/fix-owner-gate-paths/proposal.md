# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: (1) with "Owner only:" set in a tracked `AGENTS.md`, a PR that renames the `## Delivery` heading, adds a heading above the item or renames `AGENTS.md` merges through `sdd-pr.py merge` without code 8, and the next owner-only PR merges unchecked; (2) an owner-only path that `MAIN` ignores and `transport` carries (a `worktree.paths` entry, a file under an ignored `solo-sdd/`) is merged by `land-local` or `land` with code 0 and written into `MAIN`.

Cause: (1) `rule_touched` in `global/sdd_pr.py:1029-1033` looks only for the text `Owner only:` on changed lines, and `:1051` keys the patch by the new file name; `land` (`:1052`) and `land-local` (`global/sdd_dispatch.py:352-356`) compare the whole rule; (2) `global/sdd_dispatch.py:339-346` and `global/sdd_pr.py:949-951` check only the branch diff, `solo-sdd/config` and `AGENTS.md`, and `global/sdd_worktree.py:961-991` carries the transport set unchecked.

## What Changes

- `merge` compares the "Owner only:" item of the PR head's `AGENTS.md`, read at the head commit (absent when the PR renames it away), with the main folder's, as `land` does.
- `land-local` and `land` check the files `transport` would carry or conflict on against the owner-only patterns before the merge.
- `land` and `land-local` repeat the check right before the transfer: the merge may widen what it carries, and `land` of a merged PR skips the gate before the merge.
- One function of `global/sdd_pr.py` holds this check for `merge`, `land` and `land-local`; a hostile PR path, an unfetchable head copy or a failed transport plan gives code 1.

## Capabilities

### New Capabilities

### Modified Capabilities
- `pr-tool`: Owner check of the head item and carried files (added)
- `dispatch-tool`: Owner-only paths in local land

## Impact

`global/sdd_pr.py`, `global/sdd_dispatch.py`, `global/sdd_worktree.py`, `tests/test_sdd_pr.py`, `tests/test_sdd_dispatch.py`, `tests/test_cli.py`, `tests/stands/owner-paths.py`, `skills/spec-dispatch/merge.md`, `AGENTS.md`, `LESSONS.md`

## Out of Scope

- Branch name encoding and the human merge order: `fix-pr-tool-edges`.
- What `transport` carries (links, the archive, an unreadable `AGENTS.md`): `fix-worktree-transport-edges`; this change reads its plan as it is.
- The 3000-file limit of the PR files list: a separate change.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
