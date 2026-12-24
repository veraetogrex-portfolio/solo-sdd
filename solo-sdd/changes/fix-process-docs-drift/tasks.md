## 1. Implementation

- [ ] 1.1 Rows in `tests/test_skill_commands.py`: `ALGORITHM.md` stage 7 names `solo-sdd review-rules` or its fallback, and the report form of `skills/spec-audit/SKILL.md` holds `Security: rules off in this project`. They fail on the current text: `python3 tests/test_skill_commands.py`
- [ ] 1.2 Edit `ALGORITHM.md` stage 7, the report form of `skills/spec-audit/SKILL.md` and the spec-next row 5 of `docs/skills-audit.md` (`gate (text)` with the dispatcher note); `python3 tests/test_skill_commands.py` and `python3 -m unittest test_skill_ablation` from `tests/` pass
- [ ] 1.3 Refresh the skill calls table of `docs/rules-audit.md` (working copy) for every skill of `skills/`, from this project's session logs of the last 30 days; the three missing skills have rows

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-process-docs-drift` and archive the change with `solo-sdd archive fix-process-docs-drift --yes`
