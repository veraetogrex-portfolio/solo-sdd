# Proposal

## Why

Reproduced on 38d53aac (2026-12-27): change `add-x` is archived and merged on `origin/main`, the main folder has fetched but not pulled, and `sdd-dispatch-plan.py` prints `launch: add-x`. An orchestrator would do the finished work again. Expected: the change waits, with the advice to update the local branch.

The cause: `global/sdd_dispatch_plan.py:695` (`unpushed`) asks only whether the local folder has commits the remote lacks; a folder the remote no longer has gives `False`, and the archive is read only from the disk (`:772`).

## What Changes

- The plan holds back a change whose folder `origin/<main>` has removed since the local branch.

## Capabilities

### New Capabilities

### Modified Capabilities
- `spec-dispatch`: ADDED Change closed on the remote; MODIFIED Unpushed change artifacts.

## Impact

`global/sdd_dispatch_plan.py`, `tests/test_sdd_dispatch_plan.py`, `skills/spec-dispatch/SKILL.md`, `skills/spec-dispatch/report.md`

## Out of Scope

- Pulling the main branch from the planner: it changes nothing.
- `/spec-next` without the dispatcher.
- The other leftovers of this plan: fix-owner-gate-config-link, fix-transfer-merged-settings, fix-land-pull-and-title, fix-init-late-refusals, fix-ignore-class-names, fix-archive-gate-launched-review, fix-heredoc-marker-time, fix-step-file-references.

## Depends On

none

## Source

The user on 2026-12-27, asked whether to release 0.4.2, chose the button "leftovers first" (translated from Russian). The leftover as the report listed it (translated): "the planner issues a change already archived on origin while the main folder has not pulled"
