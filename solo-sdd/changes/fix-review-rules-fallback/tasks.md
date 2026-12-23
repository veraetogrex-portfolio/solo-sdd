## 1. Implementation

- [ ] 1.1 Rows of `test_review_rules_of_the_changed_folders` in `tests/test_skill_commands.py` for Requirement Review rules of the changed folders: `acceptance.md` says the task holds the text of the root file, never a command to read it, that `## Unconfirmed` ends at the next heading of level one or two, and still "if there is one" (the row of the review-principles test asserting "`REVIEW.md` from the project root, if there is one, without its `## Unconfirmed` section" stays as it is); the `## Report` form of `skills/spec-next/SKILL.md` holds `review rules: failed (exit <code>)`, copied as written in any reply language; its `Under the dispatcher` item puts that line into the findings line of the `REVIEW` field. The row asserting "(`git show <base>:REVIEW.md`), never from the working copy, and the report holds `review rules: failed (exit <code>)`" changes to the new wording with every other word kept. The new rows fail on the current text: `python3 tests/test_skill_commands.py`
- [ ] 1.2 Edit `skills/spec-next/acceptance.md` (step 7a fallback) and `skills/spec-next/SKILL.md` (`## Report` form, `Under the dispatcher` item) within the 16,000-byte budget, and the acceptance-text check of `tests/stands/review-folder-rules.py` to the new wording; `python3 tests/test_skill_commands.py` passes, its size-budget test included, and `python3 tests/stands/review-folder-rules.py` ends `5 of 5 checks passed`

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-review-rules-fallback` and archive the change with `solo-sdd archive fix-review-rules-fallback --yes`
