# Proposal

## Why

Reproduction, 2026-12-23, step 6 of the Live Scenario of the archived `review-folder-rules`: a `haiku` lead runs the laid-out `/spec-next` in a temporary repository with root, `api/` and `web/` rules, and a fake `solo-sdd` first on `PATH` exits 2 with the usage text for `review-rules`. Expected: the `Review:` task holds the root `REVIEW.md` at the base without `## Unconfirmed` (R1, no U1), and the report holds `review rules: failed (exit 2)`. Got: the report has no such line, only a paraphrase under Decisions; the task holds a command, `git show 5446203:REVIEW.md`, "without its `## Unconfirmed` section", in place of the text, so the reviewer reads U1 itself, and the task also names `api/REVIEW.md` and `web/REVIEW.md`.

Cause: the report form of `skills/spec-next/SKILL.md:83` (`## Report`) has no slot for the `review rules: failed` line, so a lead filling the form drops it; and `skills/spec-next/acceptance.md:6` says the reviewer "gets `REVIEW.md` ... (`git show <base>:REVIEW.md`)" without saying the text goes into the task, so a lead hands over the command, whose output keeps `## Unconfirmed`.

## What Changes

- The report form of `spec-next` gets a line `review rules: failed (exit <code>)` for a step 7a that used the fallback, and under the dispatcher the findings line of the status `REVIEW` field holds it.
- Step 7a's fallback says the reviewer's task holds the text of the root file at the base, never a command to read it, with `## Unconfirmed` cut up to the next heading of level one or two, as `solo-sdd review-rules` cuts it.

## Capabilities

### New Capabilities

### Modified Capabilities
- `spec-next`: Requirement Review rules of the changed folders names the text in the task and the report line, also in the status `REVIEW` field.

## Impact

`skills/spec-next/SKILL.md`, `skills/spec-next/acceptance.md`, `tests/test_skill_commands.py`, `tests/stands/review-folder-rules.py`

## Out of Scope

- The criterion "no W1" of step 5 of `review-folder-rules`, which contradicts its own `web/app.js` edit: recorded in that change's archive.
- The `solo-sdd review-rules` command itself: it works (step 5 passed).
- A report slot for the `skipped:` lines of the output (acceptance.md already says the report names them) and a rule on folder `REVIEW.md` files in the fallback: side improvements, no requirement names them.

## Depends On

none

## Source

"Yes, make the fix" (2026-12-23), answering "Make the bug-fix change for the missing report line here?" after the step-6 run.
