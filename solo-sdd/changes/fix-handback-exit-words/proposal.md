# Proposal

## Why

The handback hook lets a failed check through when the failure is spelled in words it does not know, so an orchestrator can hand back `archived` over a red run. Reproduced on main 866ff28 (2026-12-26) with `exit_zero` of `global/work_hooks.py`: `a -> exit 0; b exits 1`, `a -> exit 0 (rc=1)`, `a -> exit 0; b return code 1` and `a -> exit 0; b exited (1)` all count as a zero exit.

The cause: `EXIT_FORM` and `EXIT_BAD` (`global/work_hooks.py:3090-3093`) list `exit` and `exited` with `code`, `status` and `with`, and take signs before the number only after a plain `exit`.

The opposite case stays: `exit 0 (exited 3 workers)` is refused, since no rule tells it from `exited 3 (lint)`, and a refusal costs one rewording while a missed failure costs a red merge. The refusal gets the words it stopped at, so the orchestrator sees what to reword.

## What Changes

- The hook refuses `exits 1`, `rc=1`, `return code 1`, `returncode 1` and a number in brackets after any of the words.
- The refusal quotes the words that read as a non-zero exit.

## Capabilities

### New Capabilities

### Modified Capabilities
- `orchestrator-status`: MODIFIED Archived status exit codes; ADDED Words of an exit; ADDED The refusal quotes the exit

## Impact

- `global/work_hooks.py`
- `tests/test_work_hooks.py`
- `tests/stands/exit-words.py`

## Out of Scope

- `global/sdd_dispatch.py accept`, which runs `VALIDATE` and `LIVE` itself and reads their exit codes, not words.
- The settings block of `global/work_hooks.py`: `fix-config-broken-values`.
- Telling a count of things (`exited 3 workers`) from an exit code.

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "First the leftovers", choosing the list of leftovers of the report of 2026-12-26 over the release of 0.4.2. The item: the check of an agent's status: forms like `exits 1` and `rc=1` pass as a success, and an honest "exit 0 (exited 3 workers)" is refused.
