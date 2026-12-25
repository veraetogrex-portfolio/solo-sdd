# readme-content Delta

## MODIFIED Requirements

### Requirement: Stop conditions in the README
`docs/stop-conditions.md` SHALL list every stop condition of the process, each with the file that enforces it, name the goal of the loop (acceptance by the spec, independent review, live scenario), state that there is no token budget and why, and map the terms harness and loop to solo-sdd parts. `README.md` SHALL hold a section "How it stops" with the main conditions and an absolute link to that file.

#### Scenario: Every condition has a file
- **WHEN** a reviewer opens each file `docs/stop-conditions.md` names
- **THEN** each file holds the condition the table attributes to it

#### Scenario: Missing condition
- **WHEN** a stop condition exists in `global/AGENTS.md`, `ALGORITHM.md` or a skill and `docs/stop-conditions.md` does not list it
- **THEN** the reviewer marks the requirement as not met

#### Scenario: The text is where the row says
- **WHEN** `tests/test_readme.py` runs
- **THEN** for every row and every file the row names, a phrase of that condition is in that file, and a row whose text moved to a step file fails the test

#### Scenario: Integration gate, legacy tree and fact check
- **WHEN** a reader looks for what stops a commit on a failed `gate` integration, work in a project with only `openspec/`, or a third pass of the fact check
- **THEN** each has a row with the file that holds the rule
