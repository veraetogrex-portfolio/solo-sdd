## Live Scenario

1. `/usr/bin/python3 tests/stands/settings-stop-hooks.py`: the real hook as a process, fed the events Claude Code sends, in a real worktree whose main checkout keeps a git-ignored `solo-sdd/config`: the English final reply is blocked, the English question window is denied, a `Lookup:` on `sonnet` is denied naming `agents.lookup-model`, a `tasks.md` tick creates no `CLAIM`. The last line is `14 of 14 checks passed`.
2. After merge and `sync.py push`, `python3 sync.py status` shows no difference for `~/.claude/hooks/work_hooks.py`: the installed hook is the file step 1 ran.

## Needs

- Step 2: the merge and the deployment, done by the dispatcher.

## Fallback

Step 2: step 1, which runs the same file from the repository; the deployed copy goes to Not Verified.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: the kept findings of the plan-time run are in `analyze-plan.md`, not fixed at plan time → 17 changes were planned in one session; the orchestrator fixes every kept CRITICAL and HIGH at `spec-next` step 4a, before the first code edit, together with its own outside run.
- analyze: the plan-time findings F1, F2, F4, F5, F6 and J1 of `analyze-plan.md` → all six fixed at step 4a; for F1 the scope is narrowed, not widened: `solo-sdd check` in a worktree reads `integrations` from the worktree and writes no record, so a hook that read the main checkout's list would ask for a run that leaves no record.
- analyze: where the folder rule lives → inside the three readers of the hooks, not at each call: every present and later caller passes it.
- analyze: which keys follow the main checkout's file → all the hooks read except `integrations` and `delivery.base`, now in the requirement with a scenario, not only in Out of Scope.
- analyze: the wording of the worktree state differs between the requirement and the scenarios, kept by the judge as LOW, not fixed → the scenarios repeat the wording of the main spec's worktree scenarios.
