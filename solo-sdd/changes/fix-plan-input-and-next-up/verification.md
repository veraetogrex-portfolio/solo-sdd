## Live Scenario

1. `python3 tests/test_skill_commands.py` passes, its new rows included: the plan line step, the skills listing, `grep -nFf`, the next-up escape.
2. `python3 tests/stands/plan-input.py selftest` passes.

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
