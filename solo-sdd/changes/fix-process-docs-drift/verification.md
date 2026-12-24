## Live Scenario

1. `python3 tests/test_skill_commands.py` passes, its new tests included: `ALGORITHM.md` stage 7 names the folder review rules and their fallback, the spec-audit form has `Security: rules off in this project`, the spec-next row 5 is `gate (text)`. Its existing check that the global rules read `lessons.max-lines` covers the scenario `A project limit`.
2. `python3 tests/stands/skill-ablation.py audit` exits 0: the audit table still agrees with the skills after the row 5 change (the change itself is proven by the new test of step 1).
3. `grep -E '^\| (next-up|plan-input|review-principles) \|' docs/rules-audit.md` prints 3 lines (none before the change); every folder of `skills/` has a row, and the skills with 0 calls are named in `Needs from you`.
4. `grep -E '^\| B-1[23] .*Group 2, history narratives.*\| fixed \|$' docs/rules-audit.md` prints 2 lines: the two history rewrites the scenario `A history narrative` describes are `fixed` without a run label (true before the change too: the spec now names the practice).
5. `python3 tests/stands/security-pass.py` prints `12 of 12 checks passed`: `sync.py push` of this tree into a temporary HOME gives the agent a spec-audit with the `Security: rules off in this project` report line and an `ALGORITHM.md` with the folder review rules.
6. After the merge the dispatcher runs `python3 sync.py push`; `python3 sync.py status` shows no `outdated` or `drift` line for `spec-audit` and `ALGORITHM.md`.

## Needs

- The merge and the layout for step 6: done by the dispatcher.

## Fallback

Step 6: step 5, the same layout into a temporary HOME; step 6 goes under Not Verified.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: the kept findings of the plan-time run are in `analyze-plan.md`, not fixed at plan time → 17 changes were planned in one session; the orchestrator fixes every kept CRITICAL and HIGH at `spec-next` step 4a, before the first code edit, together with its own outside run.
- analyze: the Hook cell of spec-next row 5 → `hook: yes`, because the Agent guard could refuse an untagged subagent while the main session holds a CLAIM and `agents.executor` is not `codex`; rejected `hook: no`. The hook itself is not part of this change.
- analyze: the source of the skill calls table (this project's logs or all projects) → all projects, as the table's Source line already says; the counts stay comparable.
- analyze: no live step reached what an agent receives (CRITICAL) → step 5 lays the tree out into a temporary HOME by the existing stand `tests/stands/security-pass.py`; step 6 is the dispatcher's layout after the merge.
- analyze: a section already above a lowered limit (LOW) kept by the judge, not fixed → "SHALL hold at most" already gives the outcome.
- The skill calls table counts the subagent transcripts too → orchestrators call `spec-next` there, and without them `ui-check` and `copy-check` would stand as never called. The `my-skill` row went: its folder no longer exists.
