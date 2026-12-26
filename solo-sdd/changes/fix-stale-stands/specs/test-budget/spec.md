## ADDED Requirements

### Requirement: Stands pass on the tree that keeps them
A stand kept in `tests/stands/` SHALL not depend on a place of a text that `tests/skill_text.py` joins, on a commit that is not an ancestor of `HEAD`, or on an answer of a fake that the tool refuses. A stand that cannot be run any more SHALL be deleted when named tests hold its checks.

#### Scenario: The seven stands
- **WHEN** `test-run-budget.py`, `test-growth-brake.py`, `plan-commit-branch.py`, `plan-map-stand.py`, `rules-opt-in.py`, `change-format.py` and `ship-land.py` run on the tree of this change
- **THEN** each kept one exits 0 and its summary has no failed check; each deleted one is named with the tests that hold its checks

#### Scenario: A broken rule is still seen
- **WHEN** one rule text a repaired stand looks for is removed in a copy of the tree
- **THEN** that stand exits non-zero and names the check
