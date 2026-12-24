## Live Scenario

1. `/usr/bin/python3 tests/stands/worktree_edges.py` builds its own temporary repository, runs the real `global/sdd_worktree.py` as a command through the four cases (an archived folder gone, a symlinked file and folder, an unopenable `AGENTS.md`, `vendor/notes.md`), prints one `PASS <case>` line each with the command's own output line, then `worktree edges: 4/4`, and removes the repository.
2. `python3 tests/test_sdd_worktree.py`, `python3 tests/test_sdd_pr.py` and `python3 tests/test_sdd_dispatch.py` pass, their new rows included.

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
- analyze: what `setup`, `refresh`, `plan` and `transport` do with an unopenable `AGENTS.md` → code 1 through `BrokenSettings`; rejected: warn and go on with the defaults, which would leave the artifacts of `worktree.paths` out of the transfer right before `remove` deletes the worktree. `remove` goes on, as with broken settings.
- analyze: the reason and the skipped symlinks were lost under `sdd-pr.py` → `ship` and `land` pass the script's stderr on, and `transport` puts the symlink into the `not transported:` line the dispatcher reports.
- analyze: the text of "Ignored artifacts transport" is over the 500-character limit → the new behaviour is separate ADDED requirements, that requirement and "Worktree refresh" stay untouched.
- analyze: `plan` with code 1 stops `land` and `land-local` before the merge, while `pr-tool` let a PR merge with an unreadable main `AGENTS.md` → the scenario now speaks of `merge` without a WORKTREE, and a new one gives code 1 with a WORKTREE; rejected: `plan` going on with the defaults, then `transport` failing after the merge.
- analyze: what `remove` does with a skipped symlink → no copy, the `not transported:` line is its trace; rejected: copying the target, which can lie outside the project.
- analyze: "Ignored artifacts transport" and "Worktree refresh" have no cross-reference to "Symlinked artifacts", kept by the judge as MEDIUM, not fixed → the first is over the 500-character limit, the narrower rule names both commands itself.
- analyze: an unopenable main `AGENTS.md` that git tracks, a merged PR and `merge-by: human` have their own codes (2, 7, 8) → the new `pr-tool` scenario is narrowed to the open case, those requirements stay.
- analyze: the owner check reads `solo-sdd/config` and `AGENTS.md` of WORKTREE itself, through a symlink too → unchanged: code 8 for a differing target is the cautious answer.
- review 1, Important: a symlink outside the snapshot was not named → `transport` and `refresh` name every ignored link under the artifact roots except those `setup` made. Nit, `test_symlink_named` repeating the property test: replaced by the row for these links. Nit, `carried_config` reads through a link: kept, the docstring says so. Pre-existing: a repeated `setup` writes through a symlinked folder; `setup` runs once per worktree, not changed here.
