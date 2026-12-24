## 1. Implementation

- [x] 1.1 Tests in `tests/test_skill_commands.py`: `ALGORITHM.md` stage 7 names both `solo-sdd review-rules` and its fallback, the root `REVIEW.md` at the base without `## Unconfirmed`; the report form of `skills/spec-audit/SKILL.md` holds `Security: rules off in this project`; the spec-next row `5. Implementation` of `docs/skills-audit.md` reads `gate (text)`, `hook: yes`; and in `tests/stands/security-pass.py`, after its `sync.py push` into a temporary HOME, two checks: the three laid-out copies of spec-audit have the report line, the laid-out `ALGORITHM.md` names the review rules. All fail on the current text: `python3 tests/test_skill_commands.py`
- [x] 1.2 Edit `ALGORITHM.md` stage 7, the report form of `skills/spec-audit/SKILL.md` and the spec-next row 5 of `docs/skills-audit.md` (`gate (text)`, `hook: yes`, the reason names what holds under the dispatcher) with its row under `Gates a hook could hold`; `python3 tests/test_skill_commands.py` and `python3 tests/test_skill_ablation.py` pass
- [x] 1.3 Refresh the skill calls table of `docs/rules-audit.md` (working copy) for every skill of `skills/`, from the same source as the table (`~/.claude/projects/*/*.jsonl` and the subagent transcripts under them, all projects, `Skill` tool calls and `/<skill>` commands) for the 30 days before 2026-12-24, with the date and the number of files in its Source line; `next-up`, `plan-input` and `review-principles` have rows, every skill of `skills/` has one, the note that the cost is not measured stays, and the skills without calls stand in `Needs from you`

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-process-docs-drift` and archive the change with `solo-sdd archive fix-process-docs-drift --yes`
