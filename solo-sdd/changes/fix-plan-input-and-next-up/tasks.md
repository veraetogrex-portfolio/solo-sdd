## 1. Implementation

- [ ] 1.1 Rows in `tests/test_skill_commands.py` for the four requirements: a step of `skills/plan-input/SKILL.md` asks for the plan line, section 14 lists `/plan-input` with the skills, the check uses `grep -nFf`, `skills/next-up/SKILL.md` escapes every table cell. They fail on the current text: `python3 tests/test_skill_commands.py`
- [ ] 1.2 Edit `skills/plan-input/SKILL.md` (plan line step, `grep -nFf`) and move `/plan-input` in section 14 of `global/AGENTS.md`, `README.md` and `docs/layout.md`; the plan-input rows pass and `python3 tests/stands/plan-input.py selftest` passes
- [ ] 1.3 Edit `skills/next-up/SKILL.md` to escape `|` and line breaks in every table cell; `python3 tests/test_skill_commands.py` and `python3 tests/test_readme.py` pass

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-plan-input-and-next-up` and archive the change with `solo-sdd archive fix-plan-input-and-next-up --yes`
