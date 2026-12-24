# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: (1) in `pr` mode a change folder committed to local `main` but not pushed is issued by `sdd-dispatch-plan.py`, and the worktree from `origin/main` lacks it; (2) a failing git call (a lock, dubious ownership) reads as "no branch" and "committed", and the change is issued.

Cause: (1) `uncommitted()` in `global/sdd_dispatch_plan.py:626-631` compares only with local `HEAD`; (2) `has_branch`, `uncommitted`, `worktree_of` and `ignored_artifacts` (`:620-651`) ignore the git return code.

## What Changes

- In `pr` mode a change whose folder has local commits that `origin/<main>` lacks and a text other than there waits with the reason `not pushed`.
- A failed git call of the planner makes the changes it was about wait with the reason `git failed: git <subcommand>`, never issued.
- `skills/spec-dispatch/SKILL.md` names both reasons and what the report asks the owner for each, and fetches before the plan in `pr` mode.

## Capabilities

### New Capabilities

### Modified Capabilities
- `spec-dispatch`: Unpushed change artifacts, Unreadable git state (both added)

## Impact

`global/sdd_dispatch_plan.py`, `tests/test_sdd_dispatch_plan.py`, `skills/spec-dispatch/SKILL.md`, `skills/spec-dispatch/report.md`, `docs/layout.md`

## Out of Scope

- Git failures in the other scripts: `fix-worktree-transport-edges` (transport and removal of worktrees), `fix-pr-tool-edges` (`sdd-pr.py`), `fix-owner-gate-paths` (owner-only paths).
- A mode the owner names only in the run while `AGENTS.md` cannot be edited: the planner reads the recorded settings, where the mode is still `local`.
- A fetch by the planner: it reads the refs as they are; the dispatcher skill fetches before the plan.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
