# Proposal

## Why

The handback hook passes a status that names a failed command or another change's archive.

Reproduced on main 9240856 (2026-12-26) with `exit_zero` of `global/work_hooks.py`: `x -> exit 0, exit code 1`, `x -> exit 0; y -> exited 1` and `x -> exit 0 (y exited 1)` give True; expected False, as `x -> exit 0; y -> exit 1`. By reading: `archived_problems` checks that ARCHIVE is a folder inside the archive, never that it is the archive of CHANGE, so the folder of an earlier change passes.

The cause: `global/work_hooks.py:3068-3069` and `:3109`: the pattern for a non-zero exit wants a digit right after the word `exit`, and the two fields are never compared.

## What Changes

- `exit <n>`, `exited <n>`, `exit code <n>`, `exit status <n>`, `exited with <n>`, `exited with code <n>`, each with an optional `:`, and `code <n>` right after an arrow count as an exit code.
- The name of the ARCHIVE folder is `<date>-<CHANGE>`, else the hook names both fields.

## Capabilities

### New Capabilities

### Modified Capabilities
- `orchestrator-status`: ADDED Archive of the named change; MODIFIED Archived status exit codes.

## Impact

- `global/work_hooks.py`
- `tests/test_work_hooks.py`

## Out of Scope

- `sdd-dispatch.py accept`: it runs the commands itself.
- False refusals of the command guard.

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "Yes, take it", about the batch of the P2 and P3 findings of the audit of 2026-12-25 and the findings of the runs of 2026-12-25 and 2026-12-26. The finding: P2 "exit code 1 / exited 1 pass exit_zero", "archived status not compared with CHANGE".
