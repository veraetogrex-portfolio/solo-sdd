# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: `sdd-eval.py compare` reads the test command from the replayed copy's `AGENTS.md` after the run and the oracle meta from the copy's `.sdd-eval`; an orchestrator that edits the `Tests` row of the copy makes the oracle tests "pass" without running.

Cause: `global/sdd_eval.py:1100` calls `test_command(copy)` on the copy after the run; `:1097`, `:1122` and `:1201` read `oracle`, `tests` and `oracle_prepare` from the copy's `.sdd-eval`.

## What Changes

- `replay` records the test command and the oracle meta in the run folder outside the copy at setup, and `compare` reads them from there.

## Capabilities

### New Capabilities

### Modified Capabilities
- `dispatch-eval`: Oracle tests and comparison

## Impact

`global/sdd_eval.py`, `tests/test_sdd_eval.py`

## Out of Scope

- The metrics of the run itself: no finding.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
