# Proposal

## Why

Reproduction: `sdd-dispatch.py accept` on a status block whose `VALIDATE` command is `seq 1 500; exit 1` prints the mismatch line and then `498`, `499`, `500`, and nothing says that 497 earlier lines were dropped (test `test_long_output_only_three_lines` of `tests/test_sdd_dispatch.py`). Expected: the dispatcher, a model reading this output, can tell a cut log from a whole one. Got: a three-line tail reads as the whole failure.

Cause: `global/sdd_dispatch.py:210`, `tail(text, n)` returns the last `n` lines and drops the rest with no marker, and the `VALIDATE` and `LIVE` mismatch lines of `accept` (lines 267 and 290) print its result as is. Found by the harness audit of `rules-audit-rerun` (2026-12-23, row H-07 of `docs/rules-audit.md`, pattern "tool output truncated with no marker").

## What Changes

- The mismatch lines of `accept` put one line `… earlier lines cut` before the last three output lines when the output had more than three; the three lines and their 4-space indent do not change. Lines are counted as `tail` counts them now: the text without its trailing newlines, split by `splitlines`.
- A stand, `tests/stands/dispatch-cut-marker.py`, runs the three cases against the laid-out script for the live check.

## Capabilities

### New Capabilities

### Modified Capabilities
- `dispatch-tool`: MODIFIED requirement Status comparison (a cut output is marked).

## Impact

- `global/sdd_dispatch.py`
- `tests/test_sdd_dispatch.py`
- `tests/stands/dispatch-cut-marker.py`

## Out of Scope

- The other harness audit rows (H-03 to H-06, H-10): recorded in `docs/rules-audit.md` with their reasons.
- The 20 failure lines of `land-local` after a red check: Requirement Local land after a red check holds them at "up to 20" (493 of its 500 characters) and `test_red_junction` asserts the exact list, so a marker there is a change of that requirement of its own; `land-local` keeps its tail, and row H-07 of `docs/rules-audit.md` records this half for the owner.
- The output of `sdd-pr.py`, which has its own tail.

## Depends On

none

## Source

The harness audit run of 2026-12-23 (`docs/rules-audit-runs/2026-12-23-harness.md`, H-07): "The VALIDATE/LIVE/check output the dispatcher reads is cut to its last 3 or 20 lines with nothing saying earlier lines exist."; the owner, 2026-12-23 (translated from Russian): "Finish all the changes, why are they hanging".
