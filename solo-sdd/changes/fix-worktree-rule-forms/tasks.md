## 1. Fix

- [ ] 1.1 Test `RuleForms` in `tests/test_work_hooks.py`, named after the requirement Experiment copy carried back: every code span of `global/AGENTS.md` with `worktree add`, at least one in item 1 of section 0 and one in section 9, passes `guard_worktree` with its placeholders filled (`<project>` a folder of the test's home, `<branch>` `x`, `<name>` `x`, `<commit>` `HEAD`), the one of item 1 with its `cd <project> &&`; it fails on the current item 1 of section 0
- [ ] 1.2 `global/AGENTS.md` item 1 of section 0: the copy is made by the one line `cd <project> && git worktree add -b <branch> "${TMPDIR:-/tmp}/wt-<name>" <commit>`; section 9: the clause "the path is written in that command itself, never in a variable you set", with the test `test_worktree_path_in_the_command_the_rule_text` of `RuleForms` that fails on the current section 9; `RuleForms`, `tests/test_integration_rules.py` and `tests/test_repo_language.py` green
- [ ] 1.3 The stand `tests/stands/worktree-rule-forms.py` for the Live Scenario; `tests/affected.json` names `tests/test_work_hooks.py` for `global/AGENTS.md`

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-worktree-rule-forms` and archive the change with `solo-sdd archive fix-worktree-rule-forms --yes`
