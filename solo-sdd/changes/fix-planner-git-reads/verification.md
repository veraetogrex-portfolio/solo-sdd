## Live Scenario

1. `/usr/bin/python3 tests/test_sdd_dispatch_plan.py UnpushedAndUnreadableGit` runs the planner script on real repositories: in `pr` mode a committed change waits as `not pushed` and is issued after `git push`; under real dubious ownership every change waits as `git failed: git branch`.
2. The planner of the branch, run by hand on the main folder of this repository (`pr` mode, a real `origin`), prints a plan with exit 0, and its reasons match `git status` and `git log origin/main..main`.

## Needs

none

## Fallback

Not needed: the scenario needs nothing external.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: the plan-time findings (`analyze-plan.md`) → all 7 went into the artifacts before the first code edit.
- analyze: the delta modified "Uncommitted change artifacts" while adding other behaviour → two ADDED requirements, the old one is unchanged; its text already ranks `CLAIM`, `WAITING` and `not merged` over `not committed`.
- analyze: a remote exists but `origin/<main>` does not → `not pushed`, not "issue as in local mode" as the plan-time finding offered: the worktree starts from `origin/<main>`, so its creation would fail. Only a repository without `origin` skips the check.
- analyze: what "not pushed" compares → local commits on the folder that the remote lacks and a different text; the commits alone would hold a squash-merged folder, the text alone a folder the remote moved ahead.
- analyze: order of reasons → `git failed` first: an unread branch or folder makes every later reason a guess.
- analyze: several git calls fail at once, two scenarios named different reasons → one fixed order of the calls, in the requirement.
- analyze: the push check reads refs nobody refreshed → the skill fetches before every plan in `pr` mode; the planner itself makes no network call.
- analyze: a main folder that is not a git repository → its changes wait as `git failed: git branch`; before they were issued, but `git worktree add` cannot work there.
- analyze: "Ready changes and waves" does not name the new reasons (LOW), kept by the judge, not fixed → `not committed` lives in its own requirement the same way.
- analyze: a failed fetch before the plan had no outcome → the plan runs on the old refs and the report names the fetch error: stopping the run for a network break would hold also what is already pushed.
- analyze: a folder both squash-merged and then moved on by the remote waits as `not pushed` → accepted, the report also offers to update the local branch: telling it apart needs a text history search for a rare case.
