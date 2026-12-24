# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: a no-skill or cut variant reads the skill by `cat ~/.claude/skills/debug-*/SKILL.md`, by `cd ~/.claude/skills && cat debug-profile/SKILL.md` or by a Grep with `path: ~/.claude/skills, glob: 'debug-profile/*'`; `grade` does not mark the row `leaked`.

Cause: `leaked` in `tests/stands/skill-ablation.py:326-334` matches only a tool input naming the literal `skills/<skill>/` path.

## What Changes

- `grade` also marks a row `leaked` when a tool result holds the skill's frontmatter `name: <skill>` line or its description line.

## Capabilities

### New Capabilities

### Modified Capabilities
- `skill-ablation`: Full skill out of reach in the cut variants

## Impact

`tests/stands/skill-ablation.py`, `tests/test_skill_ablation.py`

## Out of Scope

- Reads of the skill text quoted inside other files: no finding.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
