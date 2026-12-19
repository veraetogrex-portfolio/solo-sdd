# Proposal

## Why

A duty that several entry paths need (a check, an escape, a limit, a log line) written on one path only is the bug class most repeated across the owner's projects. A scan of the `## Lessons` sections of every `AGENTS.md` under `~/Code` on 2026-12-18 found it in five of eight projects: the paid club bot (a step both webhook and polling need went into one of them), zima (text escaped in some views but not in error messages), apify-store-mcp (escaping not done by one shared function; per-call duties not at the dispatch layer), mylnitsa (the gate before a handler parsed the input otherwise than the handler's filter) and solo-sdd itself (`input-edge-forms`, which covers only edge forms of input).

Neither gate looks for it. `skills/spec-audit/SKILL.md` builds a requirement table (step 4) row by row, so a requirement met on the path the reviewer reads counts as `done`; `skills/spec-analyze/SKILL.md` pass 5 (Ambiguities) asks about states, empty cases and repeats, never about which entry paths reach a requirement (searched 2026-12-18 for "one place", "every path", "every caller", "entry point": no hit in either skill).

## What Changes

- `spec-audit` step 4 gets a shared-duty check: as a working step of the requirement table the reviewer follows the entry paths that reach each requirement's effect (an endpoint, a command, a handler, a scheduler, a CLI subcommand), a duty inside a function every followed path calls ending the walk; a duty present on one path and missing on another is a finding with both places, and its requirement gets `partial`. A shared duty that is a security control is one finding whose line, written after the security pass, carries that pass's severity or `needs validation`.
- The `spec-audit` report gets a line `Shared duties: <duty> — in <file:line>, missing on <path>` per finding and `Shared duties: not checked: <path>` per path whose code is out of reach; `Shared duties: one place` only when there is neither.
- `spec-analyze` pass 5 (Ambiguities) asks, for a requirement two or more entry paths reach, where its duty lives; a change that names two or more paths to the effect and no single place for the duty is HIGH, with the fix "name the one place every path passes".
- A stand `tests/stands/shared-duty/` with its grader `tests/stands/shared-duty.py` proves the three on subagent answers.

## Capabilities

### New Capabilities
- `shared-duty-check`: the audit and the analysis look for a duty written on one entry path when another path reaches the same effect.

### Modified Capabilities

## Impact

- `skills/spec-audit/SKILL.md`
- `skills/spec-analyze/SKILL.md`
- `tests/test_skill_commands.py`
- `tests/stands/shared-duty/`
- `tests/stands/shared-duty.py`
- `tests/test_shared_duty_stand.py`
- `tests/stands/source-over-paste.py`
- `tests/affected.json`

## Out of Scope

- The rules for owner commands in zsh: `owner-shell-zsh`.
- Secrets in error texts: `secret-error-text`.
- Rewriting `input-edge-forms` in `## Lessons`: it stays; the new check covers the wider class.
- Code checks (a linter that finds a missing duty): the check is a review step.

## Depends On

none

## Source

The owner, 2026-12-19, answering "Turn the three remaining proposals into changes through /spec-plan?" (translated from Russian): "Yes, do it".
