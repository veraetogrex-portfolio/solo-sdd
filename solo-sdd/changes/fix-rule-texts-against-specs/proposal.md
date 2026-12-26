# Proposal

## Why

Five texts of the process say less or something else than the rules they repeat.

Read on main 9240856 (2026-12-26):

- `skills/spec-next/SKILL.md:62` and `:93`: the line of the handback under the dispatcher names `review rules: failed (exit <code>)` for the `REVIEW` field but not the `skipped:` and `base not confirmed:` lines that Lines of the review rules in the report (capability `spec-next`) wants there; the report form has no place for them either.
- `skills/ship/SKILL.md:27`, step 7, gives the PR title "by `delivery.pr-title`" and does not say that a light path edit starts with the text of `commit.light-prefix`, as the global rules say.
- `ALGORITHM.md` lists the passes of `spec-analyze` without 4a and 7b.
- `ALGORITHM.md:95` and `:179`, gate G2 "no open CRITICAL and HIGH", against `skills/spec-analyze/outside-run.md`: a kept finding the author does not fix gets a line in `Decisions Without Owner` and "the change still starts". Two more copies of G2 say the same without the exception: the `spec-analyze` row of `docs/stop-conditions.md` and the Levels table of `skills/spec-analyze/SKILL.md` ("do not start code").
- The Purpose of `solo-sdd/specs/publication/spec.md:4` says the repository is public "without `solo-sdd/` in any commit"; the specs and open changes are tracked, only the archive is not.

The cause: a rule was changed in one place, and its short copies were not read again.

## What Changes

- The five texts say what the rule they repeat says.
- G2: no open CRITICAL and HIGH, where a kept finding with its reason in `Decisions Without Owner` counts as closed, an unarchived dependency never; the row of `docs/stop-conditions.md` and the Levels table of `spec-analyze` say it too.
- `docs/settings.md` names `ship` among the readers of `commit.light-prefix`.
- `skills/spec-next/SKILL.md` gets room by dropping words `acceptance.md` already holds; the stand `tests/stands/rule-copies.py` shows each rule next to its copy.

## Capabilities

### New Capabilities

### Modified Capabilities
- `spec-next`: ADDED Review rule lines named at the handback.
- `skill-commands`: ADDED Title of a light path pull request.
- `rules-hygiene`: ADDED Short copies in ALGORITHM.md, Gate G2 in its copies.

## Impact

- `skills/spec-next/SKILL.md`
- `skills/spec-analyze/SKILL.md`
- `skills/ship/SKILL.md`
- `ALGORITHM.md`
- `docs/stop-conditions.md`
- `docs/settings.md`
- `solo-sdd/specs/publication/spec.md`
- `tests/test_skill_commands.py`
- `tests/stands/rule-copies.py`

## Out of Scope

- The same lines in `skills/spec-next/acceptance.md`, which has them.
- Any change of what the gates decide: the exception of G2 is already required by Findings after the judge (capability `analyze-outside`).
- Gate G1: its texts name no condition on findings, only that the check runs.
- The texts that state the author's duty to fix a kept finding (step 4a of `spec-next`, the stage text of `ALGORITHM.md`): the duty stays, only the gate has the exception.
- The form of the status block (change `fix-handback-status-forms`) and the stands that no longer pass (change `fix-stale-stands`).

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "Yes, take it", about the batch of the P2 and P3 findings of the audit of 2026-12-25 and the findings of the runs of 2026-12-25 and 2026-12-26. The finding: P2 "base-not-confirmed line absent at SKILL.md:62 and in the report form", "ship gives a light edit the wrong PR title"; P3 "publication Purpose", "ALGORITHM.md lacks passes 4a, 7b", "G1/G2 against outside-run.md on a kept HIGH".
