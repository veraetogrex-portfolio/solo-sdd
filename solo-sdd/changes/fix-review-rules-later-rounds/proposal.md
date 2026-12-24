# Proposal

## Why

Reproduction, 2026-12-24, the two live runs of the archived `fix-review-rules-step-line`: a `haiku` lead runs the laid-out `/spec-next fix-handler` in a temporary repository whose root `REVIEW.md` holds `R1`, `## Unconfirmed` with `U1` and `## Later` with `R2`, with a fake `solo-sdd` that exits 2 for `review-rules`; round 1 gives an `Important`, so a second round runs. Expected: the round-2 task holds `R1` and `R2` as round 1 does. Got: in run A the round-2 `Review:` task held only the round-1 findings, the author's resolution and the files to read, with no rules text, though the lead called `solo-sdd review-rules` again; run B sent round 2 by `SendMessage` with no rules text either.

Cause: the Rounds item of `skills/spec-next/acceptance.md:19` says "Every later one is only the diff since the last round and the places of open findings, plus the list of findings already given", and the requirement Review rounds says the same; a lead reads "only" as the whole content of the later task and drops the rules that line 5 of the same file says to call again in every round.

## What Changes

- The Rounds item of `acceptance.md` drops "only" and gets two sentences of their own: "Every new `Review:` task of a later round or of a rerun holds the rules of the changed folders, or their fallback text, as the first round's does." and "A later round sent to the same reviewer by `SendMessage` need not repeat the rules that reviewer already got; it holds the rules that differ: added, changed or no longer applying."
- The Reviewer failure item of `acceptance.md` gets the sentence of its own "A rerun started as a new `Review:` task holds the same task plus the rules of the changed folders or their fallback text."
- The step-7a line of `skills/spec-next/SKILL.md` says: "In every round a new `Review:` task holds the output of `solo-sdd review-rules`, a `SendMessage` round the rules that differ".
- Step 5 of `ALGORITHM.md` drops "only" from "Later rounds read only the new diff and the list of findings already given" and says later rounds keep the rules of the changed folders.

## Capabilities

### New Capabilities

### Modified Capabilities
- `spec-next`: Requirement Review rounds says every new `Review:` task holds the rules of the changed folders or their fallback text, with scenarios for a later round as a new task and by `SendMessage`; Requirement Reviewer failure gets a scenario for a rerun of a `SendMessage` round as a new task.

## Impact

`skills/spec-next/acceptance.md`, `skills/spec-next/SKILL.md`, `ALGORITHM.md`, `tests/test_skill_commands.py`

## Out of Scope

- Whether a later round goes to a new `Review:` subagent or to the same one by `SendMessage`: the lead's choice stays as it is.
- Folder `REVIEW.md` files in the fallback text.
- The other inputs of a later round (delta specs, Live Scenario, check commands): no run showed them missing.

## Depends On

none

## Source

"Yes, do it here" (2026-12-24, translated from Russian), answering "Make the bug fix here for the rules text in the second review round?"; then "Yes, narrow it" (2026-12-24, translated from Russian), answering "Narrow the rule to a new Review: task and accept SendMessage to the same reviewer?" after a live run failed against the first wording
