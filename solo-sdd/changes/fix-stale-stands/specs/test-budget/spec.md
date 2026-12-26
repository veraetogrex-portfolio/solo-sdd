## ADDED Requirements

### Requirement: Stands pass on the tree that keeps them
A stand a change adds or edits in `tests/stands/` SHALL NOT depend on which file of a skill holds a text (it reads the skill through `tests/skill_text.py`), on a commit that is not an ancestor of `HEAD`, or on an answer of a fake that the tool refuses. A stand that cannot be run any more SHALL be deleted when named tests or CI steps hold its checks; the change's `verification.md` names them, and a check whose subject is gone with that reason.

#### Scenario: The nine stands
- **WHEN** the stands kept of `test-run-budget.py`, `test-growth-brake.py`, `plan-commit-branch.py`, `plan-map-stand.py`, `rules-opt-in.py`, `change-format.py`, `ship-land.py`, `integration-points.py` and `skill-compaction-budget.py` run on the tree of this change and in a fresh single-branch clone of it
- **THEN** each exits 0 and its summary has no failed check; each deleted one is named in `verification.md` with what holds each of its checks

#### Scenario: A broken rule is still seen
- **WHEN** one rule text that `test-run-budget.py`, `test-growth-brake.py`, `plan-commit-branch.py` or `integration-points.py` looks for is removed in a copy of the tree
- **THEN** that stand exits non-zero and names the check
