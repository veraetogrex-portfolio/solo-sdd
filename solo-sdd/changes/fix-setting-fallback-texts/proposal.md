# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: six skill and algorithm texts take a setting's default on a failed `solo-sdd config get` call, against the lesson setting-sources (the default only when the command or the tree is missing); `spec-plan` reads the project mode from `solo-sdd/project.md`, not from `solo-sdd config get project.stage`.

Cause: `skills/ui-check/SKILL.md:56`, `skills/spec-plan/creation.md:19`, `ALGORITHM.md:127` and `skills/project-init/SKILL.md:43`, `:79`, `:90` say "or a failed call" or the like; `skills/spec-plan/SKILL.md:13` names `solo-sdd/project.md` as the mode source.

## What Changes

- Each of the six places takes the default only when the command or the `solo-sdd/` tree is missing; a failed call is named as a failure.
- `spec-plan` reads the mode from `solo-sdd config get project.stage`.

## Capabilities

### New Capabilities

### Modified Capabilities
- `settings`: Project rules in config

## Impact

`skills/ui-check/SKILL.md`, `skills/spec-plan/creation.md`, `skills/spec-plan/SKILL.md`, `skills/project-init/SKILL.md`, `ALGORITHM.md`, `tests/test_skill_commands.py`

## Out of Scope

- `LESSONS.md` text of setting-sources: only cited, not changed.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
