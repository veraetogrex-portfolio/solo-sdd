# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: in a worktree without a `solo-sdd/config` copy, the auto-claim, the reply language and the project models of the hooks read the defaults, while the stop gates read the main folder's settings.

Cause: `global/work_hooks.py:1243` (auto-claim), `:1830` (project models), `:2917` and `:3332` (reply language) read the settings of the git top instead of going through `config_folder`, which `:3268`, `:3296`, `:3307` and `:3312` use.

## What Changes

- Every settings reader of `global/work_hooks.py` takes the folder from `config_folder`.

## Capabilities

### New Capabilities

### Modified Capabilities
- `settings`: Readers use the settings

## Impact

`global/work_hooks.py`, `tests/test_work_hooks.py`

## Out of Scope

- Readers outside the hooks (the CLI, the dispatcher): they already read the main folder.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
