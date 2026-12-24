# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: with a broken `solo-sdd/config`, `solo-sdd config get ui.widths` exits 1 with the error, and five skill and algorithm texts then tell the agent to take the setting's default (a sixth leaves out the error of a failed `config set`), against the lesson setting-sources (the default only when the command or the tree is missing). The light commit count of three skills does the same in shell: it counts by `light:` after any failure. `spec-plan` reads the project mode from `solo-sdd/project.md`, not from `solo-sdd config get project.stage`.

Cause: `skills/ui-check/SKILL.md:56`, `skills/spec-plan/creation.md:19`, `ALGORITHM.md:127` and `skills/project-init/SKILL.md:43`, `:79`, `:90` say "no command or a failed call"; the count command of `skills/spec-plan/SKILL.md:15`, `skills/report/SKILL.md:26` and `skills/work-status/SKILL.md:13` ends in `|| LP=light:`; `LESSONS.md` section setting-sources says "or the call fails"; `skills/spec-plan/SKILL.md:13` names `solo-sdd/project.md` as the mode source.

## What Changes

- The five texts that read a setting take its default only when the command or the `solo-sdd/` tree is missing; after any other failed call the step stops and the report quotes the command's error.
- `project-init` names each working copy value a failed `config set` left unwritten, with the command's error.
- The light commit count of `spec-plan`, `report` and `work-status` counts by `light:` only without the command or the tree; after any other failure it prints the error and counts nothing, and `spec-plan` stops there.
- `spec-plan` reads the mode from `solo-sdd config get project.stage`.
- The full text of the lesson setting-sources in `LESSONS.md` says the same as its line in `AGENTS.md`.

## Capabilities

### New Capabilities

### Modified Capabilities
- `settings`: Default only without the command or the tree, Light count after a failed call, Project rules in config
- `project-init`: Working copy values in the settings

## Impact

`skills/ui-check/SKILL.md`, `skills/spec-plan/creation.md`, `skills/spec-plan/SKILL.md`, `skills/project-init/SKILL.md`, `skills/report/SKILL.md`, `skills/work-status/SKILL.md`, `ALGORITHM.md`, `LESSONS.md`, `tests/test_skill_commands.py`

## Out of Scope

- The other drifts of `ALGORITHM.md`: `fix-process-docs-drift`.
- `global/AGENTS.md`: its texts already name only a missing tree or command; its other edits were `fix-global-rules-text`.
- How the `solo-sdd config` command itself prints and refuses values: `fix-settings-command-edges`.
- Texts that name a default without saying when it applies, such as "(default 5)": they do not send a failed call to the default.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
