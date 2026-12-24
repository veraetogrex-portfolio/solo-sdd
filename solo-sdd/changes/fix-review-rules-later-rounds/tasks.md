## 1. Implementation

- [ ] 1.1 Rows of `test_review_rounds_and_extra_round_for_fix_findings` in `tests/test_skill_commands.py` for Requirement Review rounds: the Rounds item of `skills/spec-next/acceptance.md` no longer says "Every later one is only the diff", and holds the sentence "Every later round's task or message holds the rules of the changed folders, or their fallback text, as the first round's does."; every existing assertion stays. The new rows fail on the current text: `python3 tests/test_skill_commands.py`
- [ ] 1.2 Edit the Rounds item of `skills/spec-next/acceptance.md`, the new sentence on a continuation line of its own (every line at most 600 characters), and step 5 of `ALGORITHM.md` ("Later rounds read" without "only", the rules of the changed folders kept); a row of the same test asserts the `ALGORITHM.md` words; `python3 tests/test_skill_commands.py` and `python3 tests/test_readme.py` pass

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-review-rules-later-rounds` and archive the change with `solo-sdd archive fix-review-rules-later-rounds --yes`
