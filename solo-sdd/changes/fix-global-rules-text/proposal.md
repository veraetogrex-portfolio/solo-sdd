# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: (1) global §12 marks an interface "draft without direction" only when `DESIGN.md` has no `Dial` line, so the template line `Dial: ENERGY n / RHYTHM n / MOTION n` counts as a direction; (2) rewording the §1 actions-first rule or the §6 step-request definition leaves the suite green; (3) §1 holds the analysis exemption and the no-file case of `No action follows:` only in a parenthesis and an inner clause; (4) the ui-direction spec names a gone `UI_EXT` list and fixed widths.

Cause: (1) `global/AGENTS.md:115` and `ALGORITHM.md:127`; (2) no `tests/test_*.py` asserts the §1 and §6 words (only the stand's selftest does); (3) `global/AGENTS.md:17`, `:19`; (4) `solo-sdd/specs/ui-direction/spec.md` (the `UI_EXT` sentence of Interface project, the "widths 1280 and 390" sentence of UI live scenario by element), while the code reads `ui.extensions` and `ui.widths`.

## What Changes

- §12 says the interface is a draft without direction when no `Dial` line of `DESIGN.md` has three numbers from 1 to 3; the interface row of the proof table in `ALGORITHM.md` says the same.
- A suite test asserts the §1 actions-first and §6 step-request words, the dials 1/1/1 of `ALGORITHM.md` stage 3, and the `ui.extensions` and `ui.widths` reads of project-init and spec-plan.
- §1 states the analysis exemption and the no-file case as sentences of their own; the §1 lines this change edits are split at sentence boundaries into continuation lines of at most 600 characters, the data-pull order kept the first sentence of its rule.
- The ui-direction spec names the `ui.extensions` and `ui.widths` settings.

## Capabilities

### New Capabilities

### Modified Capabilities
- `ui-direction`: Direction predicate, Interface project, UI live scenario by element

## Impact

`global/AGENTS.md`, `tests/test_skill_commands.py`, `ALGORITHM.md`

## Out of Scope

- The three meanings of `Check:` (the goal line, the fact-check tag, the closing count): each sits in a fixed place the graders read by position; renaming would break the stands for no reader's gain.
- Neighbouring changes that share files, with no delta overlap: `fix-setting-fallback-texts` (the same `ALGORITHM.md` interface row, `skills/project-init/SKILL.md:43`, `skills/spec-plan/creation.md:19`, `tests/test_skill_commands.py`), `fix-process-docs-drift` (`ALGORITHM.md` stage 7, `tests/test_skill_commands.py`), `fix-plan-input-and-next-up` (`global/AGENTS.md` section 14, `tests/test_skill_commands.py`). Whichever merges later rebases on the other; the new rows assert words their edits keep.
- The other lines of `global/AGENTS.md` over 600 characters: only the lines this change edits are split.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
