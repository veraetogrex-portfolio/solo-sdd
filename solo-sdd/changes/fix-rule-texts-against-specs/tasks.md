## 1. Implementation

- [x] 1.1 Requirements Review rule lines named at the handback, Title of a light path pull request, Short copies in ALGORITHM.md and Gate G2 in its copies: rows in `tests/test_skill_commands.py`, failing on the current texts; proven by that file
- [x] 1.2 The five texts, the Purpose of `publication` and the two more copies of G2 (`docs/stop-conditions.md`, `skills/spec-analyze/SKILL.md`) included, within the size budgets of `tests/skill_text.py` (`skills/spec-next/SKILL.md` is at 15,995 of 16,000 bytes: the room comes from words about the reviewer that `acceptance.md`, read at every step 7a, already holds; no instruction is dropped), and the `commit.light-prefix` row of `docs/settings.md`; the Purpose says the repository is public without the previous history and without the change archive, the specs and open changes being tracked; every existing assertion kept; proven by the same file, `/usr/bin/python3 tests/test_readme.py` and `python3 -m solo_sdd validate --all`
- [x] 1.3 The stand `tests/stands/rule-copies.py`; proven by its last line `5 of 5 places agree`

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-rule-texts-against-specs` and archive the change with `solo-sdd archive fix-rule-texts-against-specs --yes`
