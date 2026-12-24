# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: (1) the lesson-routing spec fixes 20 lines, while the rule follows `lessons.max-lines`; (2) the rules-hygiene definitions leave group-2 history rewrites (B-12, B-13) in neither class; (3) `ALGORITHM.md` stage 7 lists what the first-round reviewer gets without the folder review rules; (4) `docs/skills-audit.md` marks spec-next step 5 `gate (code)`, which holds only under the dispatcher; (5) the spec-audit report form has no `Security: rules off in this project` line, which step 4a prescribes; (6) the skill usage report of `docs/rules-audit.md` misses next-up, plan-input and review-principles.

Cause: (1) `solo-sdd/specs/lesson-routing/spec.md:24`; (2) `solo-sdd/specs/rules-hygiene/spec.md` Wording edits without a run; (3) `ALGORITHM.md:113`; (4) `docs/skills-audit.md` spec-next row 5, while `global/work_hooks.py:1855` holds it only for a subagent; (5) `skills/spec-audit/SKILL.md:23` against `:40`; (6) `docs/rules-audit.md:68-91` (a working-copy file).

## What Changes

- The lesson-routing spec names `lessons.max-lines` (default 20).
- A group-2 history narrative rewritten into the action it teaches is a wording edit.
- `ALGORITHM.md` stage 7 names the folder review rules or their fallback.
- The skills-audit row 5 of spec-next reads `gate (text)` with `hook: yes` and a row under `Gates a hook could hold`: outside the dispatcher no hook holds it.
- The spec-audit report form offers `Security: rules off in this project`.
- The skill usage table of `docs/rules-audit.md` lists every skill.

## Capabilities

### New Capabilities

### Modified Capabilities
- `lesson-routing`: Lessons without duplicates
- `rules-hygiene`: Wording edits without a run

## Impact

`ALGORITHM.md`, `docs/skills-audit.md`, `skills/spec-audit/SKILL.md`, `tests/test_skill_commands.py`, `tests/stands/security-pass.py`, `docs/rules-audit.md`

## Out of Scope

- The three meanings of `Check:`: `fix-global-rules-text` names why they stay.
- A line of the spec-audit report form for a refused security check: found by the outside analyze run, a separate change.

## Depends On

fix-setting-fallback-texts

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
