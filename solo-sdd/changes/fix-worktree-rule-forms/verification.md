## Live Scenario

1. `/usr/bin/python3 tests/stands/worktree-rule-forms.py` from the repository root prints `worktree-rule-forms: all checks passed` as its last line and exits 0. The stand lays out a temporary home by `solo-sdd install --hooks --global-rules`, takes the line item 1 of section 0 names from the `AGENTS.md` deployed there, fills the placeholders with a scratch fixture project, gives it from another folder to the `guard` entry of the deployed settings (it passes), runs it, sees the copy in the fixture's `git worktree list`, commits an edit in the copy, removes the copy with `git worktree remove` and sees the commit in the project and no copy in `git worktree list`; then the forms `git -C <fixture> worktree add` and `"$W"` are refused by the same entry.
2. `/usr/bin/python3 tests/test_work_hooks.py RuleForms` from the repository root: exit 0; run before the rule edit of task 1.2 (`global/AGENTS.md` as in 43d895f5), both tests fail, the first on item 1 of section 0 with "not a plain git worktree add".

## Needs

none

## Fallback

not needed: nothing outside the repository is used

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- live step 1 named `-m unittest tests.test_work_hooks -k RuleForms`, which cannot import `marks` from the repository root → `tests/test_work_hooks.py RuleForms`; the prose of step 2 became the stand `tests/stands/worktree-rule-forms.py` (now step 1), the command for `LIVE`.
- analyze: `cd <project>`, then the add, run as two calls makes the copy of the session's repository (the folder does not carry over between calls) → one line `cd <project> && git worktree add …` in the delta, item 1, the test and the stand.
- analyze: the clause of section 9 and its test were not named → both quoted in the delta and task 1.2.
- analyze: `$TMPDIR/wt-x` read two ways → the ban is on a variable the agent sets; the rule stays narrower than the guard, which also lets `~`, `$HOME` and `$TMPDIR` through.
