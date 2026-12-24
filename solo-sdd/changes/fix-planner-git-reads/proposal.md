# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: (1) in `pr` mode a change folder committed to local `main` but not pushed is issued by `sdd-dispatch-plan.py`, and the worktree from `origin/main` lacks it; (2) a failing git call (a lock, dubious ownership) reads as "no branch" and "committed", and the change is issued.

Cause: (1) `uncommitted()` in `global/sdd_dispatch_plan.py:626-631` compares only with local `HEAD`; (2) `has_branch`, `uncommitted`, `worktree_of` and `ignored_artifacts` (`:620-638`) ignore the git return code.

## What Changes

- In `pr` mode a change whose folder has commits not on `origin/<main>` waits with the reason `not pushed`.
- A failed git call in these readers makes the change wait with the reason `git failed: <command>`, never issued.

## Capabilities

### New Capabilities

### Modified Capabilities
- `spec-dispatch`: Uncommitted change artifacts

## Impact

`global/sdd_dispatch_plan.py`, `tests/test_sdd_dispatch_plan.py`, `skills/spec-dispatch/SKILL.md`

## Out of Scope

- Git failures outside these readers: no finding.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
