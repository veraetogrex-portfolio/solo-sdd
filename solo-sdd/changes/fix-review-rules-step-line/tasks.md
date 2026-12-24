## 1. Implementation

- [x] 1.1 Rows of `test_review_rules_of_the_changed_folders` in `tests/test_skill_commands.py` for Requirement Review rules of the changed folders: the `7a.` item of the raw `skills/spec-next/SKILL.md` text (`read_text`, not `skill_text.read`, which replaces the step line with `acceptance.md`; up to the next top-level item) holds `solo-sdd review-rules`, "every round", the root `REVIEW.md` at the base without `## Unconfirmed`, "the next heading of level one or two", "never a command", and `review rules: failed (exit <code>)`; every existing assertion stays. The new rows fail on the current text: `python3 tests/test_skill_commands.py`
- [x] 1.2 Edit the step-7a line of `skills/spec-next/SKILL.md` within the 16,000-byte budget and the 600-character line limit; `python3 tests/test_skill_commands.py` passes, its size-budget test included, and `python3 tests/test_readme.py` passes

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-review-rules-step-line` and archive the change with `solo-sdd archive fix-review-rules-step-line --yes`
