# Proposal

## Why

Five texts of the process say less or something else than the rules they repeat.

Read on main 9240856 (2026-12-26):

- `skills/spec-next/SKILL.md:62` and `:93`: the line of the handback under the dispatcher names `review rules: failed (exit <code>)` for the `REVIEW` field but not the `skipped:` and `base not confirmed:` lines that Lines of the review rules in the report (capability `spec-next`) wants there; the report form has no place for them either.
- `skills/ship/SKILL.md:27`, step 7, gives the PR title "by `delivery.pr-title`" and does not say that a light path edit starts with the text of `commit.light-prefix`, as the global rules say.
- `ALGORITHM.md` lists the passes of `spec-analyze` without 4a and 7b.
- `ALGORITHM.md:95` and `:179`, gate G2 "no open CRITICAL and HIGH", against `skills/spec-analyze/outside-run.md`: a kept finding the author does not fix gets a line in `Decisions Without Owner` and "the change still starts".
- The Purpose of `solo-sdd/specs/publication/spec.md:4` says the repository is public "without `solo-sdd/` in any commit"; the specs and open changes are tracked, only the archive is not.

The cause: a rule was changed in one place, and its short copies were not read again.

## What Changes

- The five texts say what the rule they repeat says.
- G2: no open CRITICAL and HIGH, where a kept finding with its reason in `Decisions Without Owner` counts as closed.

## Capabilities

### New Capabilities

### Modified Capabilities
- `spec-next`: ADDED Review rule lines named at the handback.
- `skill-commands`: ADDED Title of a light path pull request.
- `rules-hygiene`: ADDED Short copies in ALGORITHM.md.

## Impact

- `skills/spec-next/SKILL.md`
- `skills/ship/SKILL.md`
- `ALGORITHM.md`
- `solo-sdd/specs/publication/spec.md`
- `tests/test_skill_commands.py`

## Out of Scope

- The same lines in `skills/spec-next/acceptance.md`, which has them.
- Any change of what the gates decide.

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "Yes, take it", about the batch of the P2 and P3 findings of the audit of 2026-12-25 and the findings of the runs of 2026-12-25 and 2026-12-26. The finding: P2 "base-not-confirmed line absent at SKILL.md:62 and in the report form", "ship gives a light edit the wrong PR title"; P3 "publication Purpose", "ALGORITHM.md lacks passes 4a, 7b", "G1/G2 against outside-run.md on a kept HIGH".
