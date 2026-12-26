## ADDED Requirements

### Requirement: Short copies in ALGORITHM.md
`ALGORITHM.md` SHALL name every pass that `skills/spec-analyze/SKILL.md` has, and its gate G2, in the stage text and in the gate table, SHALL count a kept finding with its reason in `Decisions Without Owner` as closed, as `skills/spec-analyze/outside-run.md` does.

#### Scenario: A pass added to the skill
- **WHEN** a test compares the pass numbers of `skills/spec-analyze/SKILL.md` with the table of `ALGORITHM.md`
- **THEN** the two sets are equal, 4a and 7b among them

#### Scenario: Both G2 texts
- **WHEN** a test reads the two G2 lines of `ALGORITHM.md`
- **THEN** each names a kept finding with its reason in `Decisions Without Owner`
