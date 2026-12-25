## 1. Implementation

- [ ] 1.1 A test in `tests/test_skill_commands.py` that runs the command of step 7a on the rules of the scenarios, and one in `tests/test_readme.py` that looks for a phrase of every condition in every file its row names; both fail on the current texts
- [ ] 1.2 The command of `skills/project-init/SKILL.md` step 7a, and the rows of `docs/stop-conditions.md`; both test files pass

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-stop-list-and-hidden-check` and archive the change with `solo-sdd archive fix-stop-list-and-hidden-check --yes`
