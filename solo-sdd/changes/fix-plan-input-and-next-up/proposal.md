# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: (1) `/plan-input` writes an input without the line "Only the letter sections are planned" (a 2026-11-27 run graded `plan line: no`); (2) `global/AGENTS.md` lists `/plan-input` as a manual command "only when the user calls them", while its description starts it on a trigger; (3) an issue title with `|` breaks the `next-up` queue table; (4) the plan-input grep template breaks on a line holding `'`; (5) no suite test reads the plan-input text.

Cause: (1) the line stands only in the `## File form` block (`skills/plan-input/SKILL.md:50`), no step asks for it; (2) `global/AGENTS.md:129`, `skills/plan-input/SKILL.md:3`; (3) `skills/next-up/SKILL.md:32` escapes `|` only in `docs/waiting.md`; (4) `skills/plan-input/SKILL.md:23`; (5) `tests/test_skill_commands.py` never names plan-input.

## What Changes

- A step of plan-input writes the plan line before section `A`.
- Section 14, the README and `docs/layout.md` list `/plan-input` with the skills an agent starts.
- next-up escapes `|` and line breaks in every table cell it writes.
- The plan-input grep reads a quoted line from a file (`grep -nFf`).
- A suite test asserts these words.

## Capabilities

### New Capabilities

### Modified Capabilities
- `plan-input`: Only letter sections planned, Skill deployed and listed, Items checked against the repository
- `next-up`: Work queue with sources

## Impact

`skills/plan-input/SKILL.md`, `skills/next-up/SKILL.md`, `global/AGENTS.md`, `README.md`, `docs/layout.md`, `tests/test_skill_commands.py`

## Out of Scope

- The `-2` name and the unchanged earlier input of plan-input: covered by the stand, not by a suite test.

## Depends On

fix-global-rules-text

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
