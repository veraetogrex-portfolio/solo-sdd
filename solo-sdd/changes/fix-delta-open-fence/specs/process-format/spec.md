## ADDED Requirements

### Requirement: An unclosed code fence is refused
`solo-sdd validate` SHALL report an error with the file and the line of a code fence that is never closed, in every Markdown artifact it reads. `solo-sdd archive` SHALL refuse such a change before it writes anything.

#### Scenario: A fence after a scenario
- **WHEN** a delta has a complete requirement, then a line of three backticks that is never closed, then `## MODIFIED Requirements`
- **THEN** `validate` exits 1 with a line that names the spec file, the line number of the fence and `code fence`

#### Scenario: Archive of such a change
- **WHEN** `solo-sdd archive <id> --yes` runs on it
- **THEN** it exits 1, the main specs and the change folder keep their bytes

#### Scenario: A closed fence
- **WHEN** the fence is closed by a fence of the same sign, of equal or of greater length
- **THEN** no error about the fence
