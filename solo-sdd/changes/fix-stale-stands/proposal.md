# Proposal

## Why

Nine stands fail on the main branch although what they check works, so a real failure in them would go unseen.

Reproduced on main 9240856 (2026-12-26), each run as `/usr/bin/python3 tests/stands/<name>.py`:

- `test-run-budget.py` 3 of 14 steps failed, `test-growth-brake.py` 2 of 15, `plan-commit-branch.py` 7 of 9 passed: they look for texts in `SKILL.md` that moved into step files.
- `plan-map-stand.py` 9 of 11 passed: "exactly 20 code commits".
- `rules-opt-in.py` 5 of 8 passed: it takes "the released version" from the current tree.
- `change-format.py`: a traceback, `git archive ... '^' openspec`: it takes its tree from a history this repository no longer has.
- `integration-points.py` 6 of 7 (found after the plan, reproduced on c39d1049): step 7 looks in the laid-out `spec-next/SKILL.md` for texts of step 7a, which moved into `acceptance.md`.
- `skill-compaction-budget.py` 1 check failed (reported during the work, reproduced on bbf97906): it looks for every line of the skills before their split in today's skills, which later changes edited on purpose.
- `ship-land.py` 2 of 5: its fake `gh` answers `{}` to the count of files, which the tool refuses.

The cause (`plan-map-stand.py:102`, `change-format.py:34-35`, `ship-land.py:84`, `rules-opt-in.py:81`, `plan-commit-branch.py:68-69`, `test-run-budget.py:18`, `test-growth-brake.py:16`, `integration-points.py:134`, `skill-compaction-budget.py:98`): the stands read the repository by places and histories that changed, and nothing runs them after they are written.

## What Changes

- `test-run-budget.py`, `test-growth-brake.py`, `plan-commit-branch.py` and `integration-points.py` read each skill through `tests/skill_text.py`; the first two take the previous texts from `tests/stands/previous-texts/`, excerpts of commits 5221334 and 157cf51.
- `plan-map-stand.py` makes its uncounted commits in `docs/` and `solo-sdd/`, the two folders the skill leaves out.
- `rules-opt-in.py` takes the released version from the pinned commit 3df63180, laid out with `--global-rules`.
- `skill-compaction-budget.py` compares the skills before the split with the commit of the split, 253612d5, pinned next to its base 2cf3a49.
- The fake `gh` of `ship-land.py` answers the count of files and the list of files of a PR.
- `change-format.py` is deleted: its base (`openspec/` in the history) is gone and the tests hold its behaviour; `verification.md` names the test that holds each of its checks. One check had no test, several errors in the text output with their count: `tests/test_process_format.py` gets the assertion.
- A real defect a stand shows is not hidden by editing the stand: it goes into the report as a new change.

## Capabilities

### New Capabilities

### Modified Capabilities
- `test-budget`: ADDED Stands pass on the tree that keeps them.

## Impact

- `tests/stands/test-run-budget.py`
- `tests/stands/test-growth-brake.py`
- `tests/stands/plan-commit-branch.py`
- `tests/stands/plan-map-stand.py`
- `tests/stands/rules-opt-in.py`
- `tests/stands/change-format.py`
- `tests/stands/ship-land.py`
- `tests/stands/integration-points.py`
- `tests/stands/skill-compaction-budget.py`
- `tests/stands/previous-texts/`
- `tests/test_process_format.py`

## Out of Scope

- The other stands: `owner-paths.py`, `path-checklists.py`, `merge-by-human.py`, `ship-merge-gates.py` and `delivery-branches.py` pass; the rest were not run in planning. Those found stale during the work are named in `verification.md` for a change of their own.
- Running stands in CI.
- `fix-rule-texts-against-specs`, which moves texts of `skills/spec-next/` and `skills/ship/`: whichever merges second runs `integration-points.py`, `test-run-budget.py` and `test-growth-brake.py` again.

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "Yes, take it", about the batch of the P2 and P3 findings of the audit of 2026-12-25 and the findings of the runs of 2026-12-25 and 2026-12-26. The finding: P2 "five stands stale on the tree"; the runs of 2026-12-25: the fake `gh` of `ship-land.py`, `change-format.py` takes its tree from git history.
