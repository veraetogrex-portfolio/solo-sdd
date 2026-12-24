## Live Scenario

1. Run `python3 tests/stands/eval-replay.py`: the real `setup`, `run` and `compare` on a toy project of 8 changes, a fake `claude` in place of the paid one. The run of one change sets the copy's `Tests` row to `true` and edits `.sdd-eval`; `compare` still prints its failed oracle test, and the stand ends with the line `total: <n> of <n>` and code 0.
2. `python3 tests/test_sdd_eval.py` passes, the rows of the edited `Tests` row, the edited or deleted `.sdd-eval` and the missing or unreadable setup record included.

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
- analyze: where the record lives → `<folder>/runs/<id>.setup.json`, next to the run logs, not a new folder: the run folder already sits outside the copies.
- analyze: which copies need a record → every copy in the run log, merged or not: the spec lines of the report come from it too, so a missing one is never read as "no spec lines".
- analyze: a folder set up by an earlier version has no record → code 3 with the copy name, a comparison needs a new `--out` folder and new runs (`setup` refuses an existing copy); reading the values from the copy instead would bring the defect back.
- analyze: the record's fields and what `compare` takes from it did not match → the record lists exactly the seven fields `compare` reads, and an edit of any field of `.sdd-eval` is covered — `project` and `main` change the verdict too.
- analyze: `compare` without a metrics file reads `main` through `label_metrics` from the copy's `.sdd-eval`, a traceback on an edited one → `label_metrics` takes it from the setup record; keeping the read in the mark was rejected.
- review: Nit, a hand-damaged record with `null` in `tests` or `spec_notes` gives a traceback → dropped: `setup` writes the record whole through a rename and never writes such a value.
- review: Nit, no test of `setup` on a project without a `Tests` row → dropped: `test_test_command` holds the `None` and `test_no_test_command` the code 3.
- review: four Pre-existing ways to turn a red oracle green from inside the copy → named in Out of Scope, not fixed here: the base has them too, the change is about the recorded values.
