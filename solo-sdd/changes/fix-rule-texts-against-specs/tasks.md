## 1. Implementation

- [ ] 1.1 Requirements Review rule lines named at the handback, Title of a light path pull request and Short copies in ALGORITHM.md: rows in `tests/test_skill_commands.py`, failing on the current texts; proven by that file
- [ ] 1.2 The five texts, the Purpose of `publication` included, within the size budgets of `tests/skill_text.py` (`skills/spec-next/SKILL.md` is at 15,995 of 16,000 bytes: the room comes from moving explanatory text, unchanged, into `acceptance.md`; no instruction is dropped); every existing assertion kept; proven by the same file, `/usr/bin/python3 tests/test_readme.py` and `python3 -m solo_sdd validate --all`
- [ ] 1.3 The stand `tests/stands/rule-copies.py`; proven by its last line

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-rule-texts-against-specs` and archive the change with `solo-sdd archive fix-rule-texts-against-specs --yes`
