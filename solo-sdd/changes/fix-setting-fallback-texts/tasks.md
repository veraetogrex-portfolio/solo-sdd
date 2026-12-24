## 1. Implementation

- [ ] 1.1 Rows in `tests/test_skill_commands.py` for Requirement Project rules in config: the six places say the default applies only when the command or the tree is missing, with no "failed call" fallback; `skills/spec-plan/SKILL.md` names `solo-sdd config get project.stage`. They fail on the current text: `python3 tests/test_skill_commands.py`
- [ ] 1.2 Edit the six places and `skills/spec-plan/SKILL.md` step 1 (every line at most 600 characters, `SKILL.md` files within their budget); `python3 tests/test_skill_commands.py` and `python3 tests/test_readme.py` pass

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-setting-fallback-texts` and archive the change with `solo-sdd archive fix-setting-fallback-texts --yes`
