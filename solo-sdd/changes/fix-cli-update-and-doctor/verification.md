## Live Scenario

1. `python3 -m unittest test_cli` from `tests/` passes with `SOLO_SDD_TESTS=slow`, its new rows included: the update hint after a broken state, the broken TOML without `tomllib`, the `hooks` row with a removed depth variable, the unreadable log, the missing process guard script.
2. In a temporary HOME whose `~/.local/share/solo-sdd/state.json` holds `{broken`: `HOME=<tmp> python3 -m solo_sdd update` prints the upgrade command as its last line and exits 1.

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
