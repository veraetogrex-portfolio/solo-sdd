## Live Scenario

1. `/usr/bin/python3 tests/stands/run-decisions.py` and each other kept stand exit 0 on the branch and in a fresh clone made with `git clone --no-local --single-branch --branch change/fix-text-stands <worktree> <folder>`; a table of the five with the summary line before and after goes into Result. Each kept stand also exits 0 with `PATH=/usr/bin:/bin`.
2. For each repaired stand, in a copy of the tree without one of the texts it looks for, the stand fails and names the check; Result records the removed text and the failed check per stand.
3. For each deleted stand, a table of its checks and the tests that hold them, or why a check has no subject any more, goes into Result, and `git grep -l stands/<name>.py -- . ':!solo-sdd/changes'` prints nothing.

## Needs

none

## Fallback

none needed.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: no task named the reader of the skill texts -> 1.1 and 1.2 name the requirement and `tests/skill_text.py`: a new hard-coded place would pass otherwise.
- analyze: "decided from the main specs" named no spec -> 1.2 names the requirements of `skill-commands` and `public-tree` that decide: no main spec forbids the words `the owner` themselves.
- analyze: the clone's branch and the text removed per stand were not named -> steps 1 and 2 of the Live Scenario say them.
- analyze: `owner-traces.py` step 1 has no base in a single-branch clone -> 1.2 drops step 1.
- analyze (repeat): the cause of `skills-own-cli.py` was misnamed -> Why names the detection of Claude Code by `PATH` or `~/.claude`; kept stands make `.claude`, and step 1 runs them with a short `PATH` too.
- analyze (repeat): a check without a subject had no rule -> the proposal, 1.1, 1.2 and step 3 say it goes with the reason, and a check no test holds moves into a test.
- analyze (repeat, LOW): Out of Scope does not name the six other changes of the plan -> not changed: no path is shared.
