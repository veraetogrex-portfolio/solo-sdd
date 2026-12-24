# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: (1) a same-repository branch name holding `#` or `%` goes unencoded into the delete-branch and compare API paths of `sdd-pr.py`; (2) under `delivery.merge-by: human` with edited tracked files in `MAIN`, `land-local` returns 2 "main folder not clean" instead of 8 `waits for human merge`.

Cause: (1) `global/sdd_pr.py:1117` and `:1087` put `headRefName` and `baseRefName` into the path as they are, while `required_checks` quotes them (`:788`); (2) the dirty check of `global/sdd_dispatch.py:532-545` runs before the human merge check at `:558`.

## What Changes

- Branch names are URL-encoded in every API path of `sdd-pr.py`.
- `land-local` checks `merge-by: human` before the clean-folder check.

## Capabilities

### New Capabilities

### Modified Capabilities
- `pr-tool`: PR merge
- `dispatch-tool`: Local land command

## Impact

`global/sdd_pr.py`, `global/sdd_dispatch.py`, `tests/test_sdd_pr.py`, `tests/test_sdd_dispatch.py`

## Out of Scope

- Owner-only paths: `fix-owner-gate-paths`.

## Depends On

fix-owner-gate-paths

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
