# Proposal

## Why

Seven stands fail on the main branch although what they check works, so a real failure in them would go unseen.

Reproduced on main 9240856 (2026-12-26), each run as `/usr/bin/python3 tests/stands/<name>.py`:

- `test-run-budget.py` 3 of 14 steps failed, `test-growth-brake.py` 2 of 15, `plan-commit-branch.py` 7 of 9 passed: they look for texts in `SKILL.md` that moved into step files.
- `plan-map-stand.py` 9 of 11 passed: "exactly 20 code commits".
- `rules-opt-in.py` 5 of 8 passed: it takes "the released version" from the current tree.
- `change-format.py`: a traceback, `git archive ... '^' openspec`: it takes its tree from a history this repository no longer has.
- `ship-land.py` 2 of 5: its fake `gh` answers `{}` to the count of files, which the tool refuses.

The cause (`plan-map-stand.py:102`, `change-format.py:34-35`, `ship-land.py:84`, `rules-opt-in.py:81`, `plan-commit-branch.py:68-69`, `test-run-budget.py:18`, `test-growth-brake.py:16`): the stands read the repository by places and histories that changed, and nothing runs them after they are written.

## What Changes

- Each of the seven passes on the current tree by reading the skill through `tests/skill_text.py`, a base pinned by hash or a fixture of its own, and the answers the tools ask for.
- A stand whose behaviour the tests already hold and whose base is gone is deleted, and `verification.md` names the test that holds each of its checks.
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

## Out of Scope

- The other stands: `owner-paths.py`, `path-checklists.py`, `merge-by-human.py`, `ship-merge-gates.py` and `delivery-branches.py` pass; the rest were not run in planning.
- Running stands in CI.

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "Yes, take it", about the batch of the P2 and P3 findings of the audit of 2026-12-25 and the findings of the runs of 2026-12-25 and 2026-12-26. The finding: P2 "five stands stale on the tree"; the runs of 2026-12-25: the fake `gh` of `ship-land.py`, `change-format.py` takes its tree from git history.
