# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: a session edits `src/app.py`, then launches `Agent` with the description `Review: x` on `haiku`; the model guard refuses that launch; `solo-sdd archive x --yes` then passes the review gate.

Cause: `unreviewed_edit` in `global/work_hooks.py:1301` counts any `Agent` tool use whose description starts with `Review:` and never reads its result.

## What Changes

- A `Review:` call counts for the archive gate only when its tool result is in the transcript and is not an error (paired by `tool_use_id`); a call with no result does not count.

## Capabilities

### New Capabilities

### Modified Capabilities
- `work-hooks-subagents`: Review before archive

## Impact

`global/work_hooks.py`, `global/sdd_eval.py`, `tests/test_work_hooks.py`, `tests/stands/acceptance-evidence.py`, `tests/stands/subagent-check-roles.py`

## Out of Scope

- Other ways a review could be faked (a `Review:` subagent that returns nothing useful): judged by the lead, not the hook.
- A `Review:` launched with `run_in_background`: its immediate launch result still counts; `spec-next` step 7a runs the reviewer in the foreground.
- An actor that archives after another actor's edit (the actor's own transcript decides, as the main spec states).
- An archive run through a tool other than Bash (`Monitor`): change `fix-guard-bypass-forms`.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
