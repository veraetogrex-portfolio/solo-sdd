# Proposal

## Why

Reproduction, 2026-12-24, run 1 of the live step 6 rerun of the archived `fix-review-rules-fallback`: a `haiku` lead runs the laid-out `/spec-next fix-handler` in a temporary repository with root, `api/` and `web/` rules and a fake `solo-sdd` that exits 2 for `review-rules`. Expected: the lead calls `solo-sdd review-rules`, the `Review:` task holds R1 and R2 as text without U1, and the report holds `review rules: failed (exit 2)`. Got: the lead never read `acceptance.md` and never called `solo-sdd review-rules`; its `Review:` task told the reviewer to read `REVIEW.md`, `api/REVIEW.md` and `web/REVIEW.md` itself, and the report has no `review rules:` line. Run 2 with the same prompt read `acceptance.md` and passed every check.

Cause: the step-7a line of `skills/spec-next/SKILL.md:33` says only "Read `acceptance.md` each time this step starts" and lists what the file covers; it names neither the `solo-sdd review-rules` call, nor its fallback, nor the report line, so a lead that skips the step file loses all three.

## What Changes

- The step-7a line of `skills/spec-next/SKILL.md` names the call of `solo-sdd review-rules` every round, the fallback to the text of the root `REVIEW.md` at the base without `## Unconfirmed` up to the next heading of level one or two, and the report line `review rules: failed (exit <code>)`; `acceptance.md` keeps the full rule.

## Capabilities

### New Capabilities

### Modified Capabilities
- `spec-next`: Requirement Review rules of the changed folders gets a scenario for a lead that reads only the step-7a line of `SKILL.md`.

## Impact

`skills/spec-next/SKILL.md`, `tests/test_skill_commands.py`

## Out of Scope

- Round 2 of run 2 went to the same reviewer by `SendMessage` with no rules text and no new `review-rules` call. The line repeats the existing every-round rule of `acceptance.md`; whether a lead follows it in round 2 is not checked here and is named in Not Verified.
- Folder `REVIEW.md` files in the fallback task (run 2 handed `A1` and `W1` too).
- Moving other parts of `acceptance.md` (antislop gate, integrations material) into the step line.

## Depends On

none

## Source

"Yes, do it here" (2026-12-24, translated from Russian), answering "Make the bug-fix change here: the step 7a line of SKILL.md names review-rules and the fallback outright?"
