## 1. Fix

- [ ] 1.1 Test `RuleForms` in `tests/test_work_hooks.py`, named after the requirement Experiment copy carried back: every `git worktree add` example of `global/AGENTS.md`, placeholders filled with literal names, passes `guard_worktree`; it fails on the current item 1 of section 0
- [ ] 1.2 `global/AGENTS.md` item 1 of section 0: the copy is made from the project's folder by `cd <project>` and the plain `git worktree add -b <branch> "${TMPDIR:-/tmp}/wt-<name>" <commit>`; section 9: the path stands in the command itself, never in a variable, with a test for the requirement Worktree path in the command; `RuleForms`, `tests/test_integration_rules.py` and `tests/test_repo_language.py` green

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-worktree-rule-forms` and archive the change with `solo-sdd archive fix-worktree-rule-forms --yes`
