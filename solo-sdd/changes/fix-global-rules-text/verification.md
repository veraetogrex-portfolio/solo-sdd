## Live Scenario

1. `python3 tests/test_skill_commands.py` passes, its new rows included: §12 and the `ALGORITHM.md` interface row name the three numbers, the §1 and §6 words and the data-pull order are asserted, the exemption and the no-file case are sentences of their own, project-init and spec-plan read `ui.extensions` and `ui.widths`.
2. `python3 tests/stands/action-first.py selftest` passes on the edited §1.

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
- analyze (step 4a): no action-first delta requirement for the §1 split → the split keeps every word of the main action-first requirements (the exemption and the no-file case keep their meaning, only their form changes from a parenthesis and an inner clause to sentences), so the main spec stays true as written.
- analyze (step 4a): the `Interface project` and `UI live scenario by element` requirements → project-init and spec-plan already read `ui.extensions` and `ui.widths`; only the spec text changes, and the new rows pin the reads.
- analyze (step 4a): the shared `ALGORITHM.md` interface row with `fix-setting-fallback-texts` → no Depends On: that change is not claimed now and starts from the main branch after this merge; it edits the fallback clause of the row, this change the Dial clause.
