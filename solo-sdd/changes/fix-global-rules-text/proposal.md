# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: (1) global §12 marks an interface "draft without direction" only when `DESIGN.md` has no `Dial` line, so the template line `Dial: ENERGY n / RHYTHM n / MOTION n` counts as a direction; (2) rewording the §1 actions-first rule or the §6 step-request definition leaves the suite green; (3) §1 holds the analysis exemption and the no-file case of `No action follows:` only in a parenthesis and an inner clause; (4) the ui-direction spec names a gone `UI_EXT` list and fixed widths.

Cause: (1) `global/AGENTS.md:115`; (2) no `tests/test_*.py` asserts the §1 and §6 words (only the stand's selftest does); (3) `global/AGENTS.md:17`, `:19`; (4) `solo-sdd/specs/ui-direction/spec.md`, while the code reads `ui.extensions` and `ui.widths`.

## What Changes

- §12 says the interface is a draft without direction when no `Dial` line of `DESIGN.md` has three numbers from 1 to 3.
- A suite test asserts the §1 actions-first and §6 step-request words.
- §1 states the analysis exemption and the no-file case as sentences of their own.
- The ui-direction spec names the `ui.extensions` and `ui.widths` settings.

## Capabilities

### New Capabilities

### Modified Capabilities
- `ui-direction`: Direction predicate, Interface project, UI live scenario by element

## Impact

`global/AGENTS.md`, `tests/test_skill_commands.py`, `ALGORITHM.md`

## Out of Scope

- The three meanings of `Check:` (the goal line, the fact-check tag, the closing count): each sits in a fixed place the graders read by position; renaming would break the stands for no reader's gain.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
