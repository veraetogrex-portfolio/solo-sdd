# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: in a worktree without a copy of the git-ignored `solo-sdd/config`, the auto-claim, the reply language and the project models of the hooks read the defaults, while the stop gates read the main checkout's settings.

Cause: `global/work_hooks.py:1245` (auto-claim), `:1837` (project models), `:2933` (question window) and `:3355` (final reply) read the settings of the git top instead of going through `config_folder`, which the stop gates at `:3291`, `:3319`, `:3330` and `:3335` use.

## What Changes

- The three settings readers of the hooks, `gate_settings`, `reply_language` and `project_model` in `global/work_hooks.py`, take the folder from `config_folder` themselves, so the auto-claim, the reply language, the project models and the stop gates all follow the main checkout's file in a worktree without a git-ignored copy.

## Capabilities

### New Capabilities

### Modified Capabilities
- `settings`: Readers use the settings, Project models within the machine policy, Stop gate switches

## Impact

`global/work_hooks.py`, `tests/test_work_hooks.py`, `tests/stands/settings-stop-hooks.py`

## Out of Scope

- The keys `integrations` and `delivery.base` in the hooks: they stay read from the worktree, as `solo-sdd check` reads them. There `solo-sdd check` answers "no integrations enabled" and writes no record, so a stop gate that read the main checkout's list would ask for a run nobody can make. Moving both together is a separate change.
- A `solo-sdd/config` that git neither tracks nor ignores: `config_folder` keeps its rule.
- Readers outside the hooks (the CLI, the dispatcher).
- The neighbours of the same audit: fix-settings-command-edges, fix-worktree-transport-edges, fix-archive-gate-refused-review, fix-cli-update-and-doctor, fix-guard-bypass-forms, fix-process-docs-drift.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
