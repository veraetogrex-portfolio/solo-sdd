## Live Scenario

1. `python3 tests/test_settings.py` and `python3 tests/test_settings_ui.py` pass, their new rows included: the vertical tab refused with exit 1, the subfolder tree read by `ignore`, the symlink refused, the escaped control character.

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
