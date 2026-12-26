# Proposal

## Why

The handback hook passes a status that names a failed command or another change's archive.

Reproduced on main 9240856 (2026-12-26) with `exit_zero` of `global/work_hooks.py`: `x -> exit 0, exit code 1`, `x -> exit 0; y -> exited 1` and `x -> exit 0 (y exited 1)` give True; expected False, as `x -> exit 0; y -> exit 1`. By reading: `archived_problems` checks that ARCHIVE is a folder inside the archive, never that it is the archive of CHANGE, so the folder of an earlier change passes.

The cause: `global/work_hooks.py:3068-3069` and `:3109`: the pattern for a non-zero exit wants a digit right after the word `exit`, and the two fields are never compared.

## What Changes

- `exit <n>`, `exited <n>`, `exit code <n>`, `exit status <n>`, `exited with <n>`, `exited with code <n>`, each with an optional `:` or `=`, and `code <n>` right after an arrow count as an exit code; without an arrow a non-zero one anywhere in the value refuses.
- The name of the ARCHIVE folder is `<YYYY-MM-DD>-<CHANGE>`, else the hook names both fields.
- The stand `tests/stands/handback-forms.py` shows both on the laid-out hook.

## Capabilities

### New Capabilities

### Modified Capabilities
- `orchestrator-status`: MODIFIED Archived status archive evidence, Archived status exit codes.

## Impact

- `global/work_hooks.py`
- `docs/hooks.md`
- `tests/test_work_hooks.py`
- `tests/stands/handback-forms.py`

## Out of Scope

- `sdd-dispatch.py accept`: it runs the commands itself.
- False refusals of the command guard.
- The owner gate in `global/work_hooks.py`: the open change fix-owner-gate-agents-settings.

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "Yes, take it", about the batch of the P2 and P3 findings of the audit of 2026-12-25 and the findings of the runs of 2026-12-25 and 2026-12-26. The finding: P2 "exit code 1 / exited 1 pass exit_zero", "archived status not compared with CHANGE".
