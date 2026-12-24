# Analyze at plan time (2026-12-24)

The judge's kept findings of the outside run of `spec-plan` step 7a, for the author at `spec-next` step 4a. The attackers mostly hit the session's limit of 20 concurrent subagents, so most passes ran in the judge's own clean session.

Analyze: 9 found, kept 8 (CRIT 1 = Depends On open, intended: drop), HIGH 1 (in session)
2 HIGH: SkillsAudit is in tests/test_skill_commands.py:1050 (not test_skill_ablation); add 1.1 row asserting spec-next `5. Implementation` reads `gate (text)`; step 2 -> python3 -m unittest test_skill_commands.SkillsAudit
3 MED: step 3: `grep -E '^\| (next-up|plan-input|review-principles) \|' docs/rules-audit.md` prints 3 lines
4 MED: row 5 Hook cell: name hook: yes/no (gate (text) row needs it, skill-ablation.py:148); hook: yes needs a row under "Gates a hook could hold" (:150)
5 MED: 1.3 source: pick one (table Source line says ~/.claude/projects/*/*.jsonl all projects as of 09.11.2026); update Source line date and scope
6 MED: 1.1 asserts both `solo-sdd review-rules` and the root REVIEW.md fallback
7 MED: lesson-routing "(20 when the command or the `solo-sdd/` tree is missing)"
8 MED: live step naming existing test_skill_commands.py:488 row and rules-audit B-12/B-13 rows as checks for the two scenarios
