## Live Scenario

1. `python3 tests/stands/review-folder-rules.py` from the repository root builds a temporary repository whose `solo-sdd/config` is ignored, with `REVIEW.md` on `main` and a branch `old` without it, and runs the real `solo-sdd review-rules` in a worktree of it. With `delivery.base: old` in the worktree's copy the command prints `review rules: delivery.base changed by this change` and exits 1; with no config in the worktree it prints the `REVIEW.md` of `main` and exits 0. The stand exits 0, and its last line is `<n> of <n> checks passed` with equal numbers.
2. `/usr/bin/python3 -m unittest test_integration_run.ReviewRules` from `tests/` passes.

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
- analyze: plan-time findings 1-7 → all fixed: the live scenario runs the real command through a stand; the class is named in its real file; a worktree without the config takes the main checkout's value; one function gives the value; the rule is an ADDED requirement, so the full text of Rules the change writes stays as it is; the index decides "tracked", since git lists changes by it; the exclude-file line is dropped.
- A main checkout whose `delivery.base` the owner changes during the work → the worktree's older copy is refused with the same line; a wrong refusal is safer than rules from a wrong base, and an ignored copy brought up to date clears it.
- analyze: own run, 13 findings after the merge, 9 kept, all fixed. A missing file or key in the main checkout → counts as empty, and a worktree file with another value is refused, since a silent choice of either side could move the base; rejected: taking the worktree's value when the main checkout has none.
- analyze: a tracked config the change deletes → still refused by the diff rule, as before; rejected: exempting it as a worktree without the file.
- analyze: how the main checkout is found → only a linked worktree looks for it, so a submodule's or a separate git folder's own checkout keeps its value; a linked worktree of one, or of a bare repository, keeps its own too (Out of Scope); rejected: refusing them, which would stop every review there.
- analyze: an untracked config git does not ignore → refused as before, also with the same base, since the diff adds `delivery.base`; now a scenario. The repeat run gave 4 findings, all fixed.
