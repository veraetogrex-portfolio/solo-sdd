## Live Scenario

1. `python3 tests/stands/acceptance-evidence.py` prints every check passed, the new one included: on the real `global/work_hooks.py`, a transcript with an edit and a `Review:` call followed by the real hook-refused result line (`PreToolUse:Agent hook error: ...`, `is_error: true`) makes `solo-sdd archive add-words --yes` refused naming `src/app.py`, and the same call with a non-error result passes.
2. `python3 tests/test_work_hooks.py` passes, its new rows included (a refused review, a review with no result, a review launched before the edit).

## Needs

none

## Fallback

Not needed: the scenario needs nothing external.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: the kept findings of the plan-time run are in `analyze-plan.md`, not fixed at plan time → 17 changes were planned in one session; the orchestrator fixes every kept CRITICAL and HIGH at `spec-next` step 4a, before the first code edit, together with its own outside run.
- Review with no result: does not count (the spec's scenario "A review with no result") → a foreground review always has its result before the next call; a call with no result is still running or shares the archive's message, so counting it would pass an unfinished review. The passing fixtures gain a result line (setup only, assertions kept).
- Where results are read: the shared `transcript-events` block, opt-in by a keyword so `stop` does not parse every tool result line; only `type: user` lines count, so an `api-request-blob` copy of a result is not read twice; an `is_error` other than absent or `false` is an error.
- "A file tool" in the requirement means `Write`, `Edit`, `MultiEdit` and `NotebookEdit`, as `transcript_events` reads them.
- Fixture line: the content of a real hook-refused `Agent` result of 2026-11-30 (`PreToolUse:Agent hook error: ...`), with its private context fields removed.
- Order: the `Review:` call comes after the first code edit and its non-error result after the call (scenario "A review launched before the edit"), as the gate read calls before this change.
