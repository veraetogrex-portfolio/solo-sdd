## Live Scenario

1. `python3 tests/test_skill_commands.py` passes, its new rows included: `ALGORITHM.md` stage 7 names the folder review rules, the spec-audit form has `Security: rules off in this project`.
2. `python3 tests/stands/skill-ablation.py` table check: `python3 -m unittest test_skill_ablation.SkillsAudit` from `tests/` passes with the row 5 mark changed.
3. `grep -c '^| ' docs/rules-audit.md` rows of the skill calls table include `next-up`, `plan-input` and `review-principles`.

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
