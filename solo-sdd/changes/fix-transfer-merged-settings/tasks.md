# Tasks

## 1. Fix

- [ ] 1.1 **Requirement: Settings of a merged carried AGENTS.md**: the stand `tests/stands/transfer-merged-settings.py` with real git and the real `land-local`: the scripts of 38d53aac carry the setting, this tree's give code 8 (scenarios 1 and 3, failing on the current code); 4 (code 0) and A text conflict (code 6) are rows that stay; The stand has no golden answer in the reach of what it tests, pins the scripts of 38d53aac as the base by `git show`, and removes its folders itself.
- [ ] 1.2 The checks read the bytes `plan` of `sdd_worktree.py` computes, by the one code that writes them: no second merge in `sdd_pr.py`. Rows for `land` before the merge, of a merged PR and `--after-merge` (fake `gh`) in `tests/test_sdd_pr.py`; an `sdd-worktree.py` next to the script that is older than this change is a failed check (code 1, for a merged PR 7), not a skipped one
- [ ] 1.3 **Requirement: Settings of a merged carried AGENTS.md** (in the test name): a property-based test (Hypothesis, `max_examples=20`: each example starts git): for random section edits of both copies, a setting under a heading one side drops and a conflicting line among them, the settings the check compares equal those of the file `transport` then writes; it fails when the check reads WORKTREE's copy instead

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-transfer-merged-settings` and archive the change with `solo-sdd archive fix-transfer-merged-settings --yes`
