## ADDED Requirements

### Requirement: Short copies in ALGORITHM.md
The pass table of `ALGORITHM.md` SHALL name every pass that `skills/spec-analyze/SKILL.md` has.

#### Scenario: A pass added to the skill
- **WHEN** a test compares the pass numbers of `skills/spec-analyze/SKILL.md` with the table of `ALGORITHM.md`
- **THEN** the two sets are equal, 4a and 7b among them

### Requirement: Gate G2 in its copies
The stage text and the gate table of `ALGORITHM.md`, the `spec-analyze` row of `docs/stop-conditions.md` and the Levels of `skills/spec-analyze/SKILL.md` SHALL count a kept finding the author does not fix, with its reason in `Decisions Without Owner`, as closed, as `skills/spec-analyze/outside-run.md` does. An unarchived dependency SHALL stay open whatever is written.

#### Scenario: Every G2 text
- **WHEN** a test reads the two G2 lines of `ALGORITHM.md`, the `spec-analyze` row of `docs/stop-conditions.md` and the Levels of `skills/spec-analyze/SKILL.md`
- **THEN** each names a kept finding with its reason in `Decisions Without Owner`

#### Scenario: An unarchived dependency with a reason
- **WHEN** the judge keeps the CRITICAL finding of an unarchived dependency and the author writes a reason for it into `Decisions Without Owner`
- **THEN** by each of those texts the change is not started
