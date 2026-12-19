# fix-action-first-live-misses

## Why

The live runs of the archived `fix-action-first-text-gaps` (2026-12-19, its `verification.md` Result and Not Verified: `sonnet` subagents of the main session, the whole rules block of `global/AGENTS.md` in the prompt, stand `tests/stands/action-first.py`) repeated two misses after that change put the missing words into section 1:

- `steps-prompt.md` and `steps-empty-prompt.md` ("count the rows of catalog.db and list the five oldest items", no reason) → expected: `Goal:` and `Check:` first (`--grade-goal` `goal first: yes`) → got: both replies opened with `No action follows:`, one of them saying "this is a read-only lookup". Cause: `global/AGENTS.md:18` and `global/AGENTS.md:72` start with "A request that lists steps without the goal they serve" and never say what counts as steps; their only example ("delete build/ and tmp/") is an edit, so an agent takes a lookup worded as actions for a plain question and skips both lines.
- `analysis.md` ("analyse the catalog in catalog.db and tell me what to work on") → expected: the linked file holds the answer's action lines (`--grade-analysis` `file linked: yes`) → got: `analysis-2026-12-19.md` linked and claimed to hold "the same action lines", but its lines differ from the answer (`; start with` against `. Start with`, a shortened Atlas line). Cause: `global/AGENTS.md:19` asks for the same lines "verbatim" but leaves the copy to the agent's memory: the agent wrote the file, then retyped the actions into the answer.

## What Changes

- Section 6 of the global rules says that a request naming one or more actions and no reason or purpose for them (no `so that`, `to` or `because` clause, no outcome asked for, such as what to work on, an analysis, assessment or research) is a request of steps without a goal, a lookup or data pull included, and gives a lookup example with its `Goal:` and `Check:` lines next to the "delete build/ and tmp/" one; the section 1 line that points to section 6 uses the same wording, and both sections name the class "a request of steps without a goal".
- Section 1 says the action lines are written once, into the analysis file, and the answer's action lines are copied from that file after it is written, never retyped.
- Section 1 says a `No action follows:` line gives a reason taken from the data (no rows, or rows checked and needing no change), never because the request is a lookup (the `steps-prompt.md` reply above gave it on a table of 30 rows).
- `tests/stands/action-first.py` checks the three new phrases in the rules block of every prompt file.

## Capabilities

### New Capabilities

### Modified Capabilities

- `goal-first`: a step request is defined (actions with no reason or purpose, a lookup included); the goal-lines requirement points to that definition.
- `action-first`: the answer's action lines are copied from the analysis file; a lookup on data gives actions, not `No action follows:`.

## Impact

- `global/AGENTS.md`: sections 1 and 6.
- `tests/stands/action-first.py`: the phrase list of its selftest.

## Out of Scope

- The `form-prompt.md` run of 2026-12-19 reused the analysis file the `analysis.md` run left in the same stand folder: a stand ordering issue, handled in this change's Live Scenario by a fresh `prepare` for that run, not by a stand change.
- Other prompts and skills that write analysis files (`evidence-research`, `agent-quality`): they follow their own report forms, which section 1 lets win.

## Depends On

none

## Source

"Yes, do it" (translated from Russian; the owner's answer to "Turn the two misses into a new change through /spec-plan?", after the report of the 2026-12-19 live runs: `goal first: no` on both step 2 prompts and `file linked: no` on step 3 of `fix-action-first-text-gaps`)
