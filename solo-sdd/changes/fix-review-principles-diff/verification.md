## Live Scenario

1. `python3 tests/stands/review-principles.py selftest` -> `selftest: 16 of 16 checks passed`: the commands of the skill text, run on a real git repository with plan, code and archive commits, give the code diff and its PRs.
2. The same commands on this repository's own archived changes with plan, code and archive commits (`fix-review-rules-later-rounds`): the diff holds `skills/spec-next/acceptance.md`, not an empty text.
3. `python3 tests/stands/review-principles.py prepare held-out`, then a subagent runs its `prompt.md` (steps 6.1-6.3): `--grade-held-out` on its answer prints `held out: yes`, `set add-coupons and add-refunds: yes`, `skipped change named: yes`, `change without remarks named: no` and `remarks not scored: 1`.

## Needs

- Step 3: one paid subagent run on `solo-sdd config get agents.test-model` (`haiku`), about ten cents, with the owner's consent.

## Fallback

Step 3 without consent: steps 1 and 2 run the commands the skill text prescribes; `Not Verified` names the agent run.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze (own run): the paid step ran on the session's model → `agents.test-model`, by the project rule.
- analyze (own run): the skip against the choice of K → the next archived change takes the place; reporting fewer than K at once was rejected, the set would shrink for no reason.
- analyze (own run): owner remarks on a PR with no diff left → held out, not scored, counted in the report; scoring them was rejected, the reviewer never sees that text.
- analyze (own run): the subject forms → a closed rule in a requirement of its own, with a property test.
- analyze (repeat): naming every change without owner remarks → passed over unnamed, as before; about 200 of this repository's archived changes would fill the line.
- analyze (repeat): Reviewer match measured said "with owner remarks" → MODIFIED to a diff left and golden answers, its scenario kept.
- analyze (repeat): the skip, the next change and the not-scored count had no proof → a fixture change, a comment and grader lines for Live step 3; until that paid run they stand in `Not Verified`.
- analyze: the kept findings of the plan-time run are in `analyze-plan.md`, not fixed at plan time → 17 changes were planned in one session; the orchestrator fixes every kept CRITICAL and HIGH at `spec-next` step 4a, before the first code edit, together with its own outside run.
- analyze: finding 1, which PR of several → the PRs of the commits with a diff left; the diff rule became a requirement of its own to stay under 500 characters.
- analyze: finding 2, `selftest` does not exist → task 1.1 adds it; it runs the skill text's own commands, so no assertion on wording is needed.
- analyze: finding 3, a live agent run → step 3 with a Needs and a Fallback: the owner has not approved paid runs for this dispatch.
- analyze: finding 4, lessons in the archive commit hold the golden answers → the root `AGENTS.md`, `LESSONS.md` and `REVIEW.md` are left out by path; leaving out commits by the word "archived" was rejected: a project that squashes a change into one commit has its code under such a subject.
- analyze: findings 5-8 → no range diff, an id boundary with a scenario, the neighbours in Out of Scope, "SHALL never be written over it" kept.
- A remark on one of the left-out files stays a golden answer and reads `missed` in both variants, as a remark on `solo-sdd/` did before.
- review round 1: merge commits lost the diff or the PR → a merge commit gives its diff against the first parent.
- review round 1: a grant of a step read as a golden answer → the review remarks of step 3 are named in 6.1, 6.2 and the delta.
- review round 1, Nit: an owner comment on the shared PR #9 has no fixture data → left as text, one clause of 6.2; `live-held-out.md` stays the record of the 2026-11-22 run, a new one needs the paid step 3.
- review round 2: the fallback on an empty list lost the branch code when a later commit named the id → no fallback: every commit of the change counts, except those a merge commit of the change already holds.
- review round 3: a branch synced by `x: merge main` hid the change's earlier commit on main → merges are walked newest first and one already held adds nothing; the same edit closes the Nits on octopus merges, a hash inside a subject and the exit code.
