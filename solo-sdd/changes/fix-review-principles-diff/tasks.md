## 1. Implementation

- [ ] 1.1 A fixture in `tests/stands/review-principles.py` for Requirement Golden answers held out: one change with a plan commit, a code commit and an archive commit; the grader expects the code diff. It fails on the current text: `python3 tests/stands/review-principles.py selftest`
- [ ] 1.2 Edit step 1 (Set) of `skills/review-principles/SKILL.md` to take every commit naming the id, outside `solo-sdd/`, with the three subject forms; `python3 tests/stands/review-principles.py selftest` and `python3 tests/test_skill_commands.py` pass

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-review-principles-diff` and archive the change with `solo-sdd archive fix-review-principles-diff --yes`
