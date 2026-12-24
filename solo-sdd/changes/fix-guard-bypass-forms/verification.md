## Live Scenario

1. `python3 tests/test_work_hooks.py` passes, its new rows included: the three `tee` forms refused, `git push --mirror` refused, a `Monitor` call with `tail -f .env` refused, the GraphQL mutation passes.
2. In a temporary HOME, `solo-sdd install --hooks` writes a `guard` entry whose matcher holds `Monitor`: `python3 -m unittest test_cli.Hooks` from `tests/` passes.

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
