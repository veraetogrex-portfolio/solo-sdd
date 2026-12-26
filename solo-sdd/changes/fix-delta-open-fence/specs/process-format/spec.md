## ADDED Requirements

### Requirement: An unclosed code fence is refused
`solo-sdd validate` SHALL report an error with the file and the line of a code fence that is never closed in a main spec, a delta, `proposal.md`, `verification.md` or `tasks.md`. `solo-sdd archive` SHALL refuse a change with such a fence in one of its artifacts or in a main spec its delta updates, before it writes anything, and `validate <id>` SHALL report the same.

#### Scenario: A fence after a scenario
- **WHEN** a delta has a complete requirement, then a line of three backticks that is never closed, then `## MODIFIED Requirements`
- **THEN** `validate` exits 1 with a line that names the spec file, the line number of the fence and `code fence`

#### Scenario: Another artifact
- **WHEN** the unclosed fence stands in `proposal.md`, `verification.md` or `tasks.md` of a change, or in a main spec
- **THEN** `validate --all` exits 1 with one line that names that file, the line number of the fence and `code fence`, also when open changes update that main spec

#### Scenario: A main spec the delta updates
- **WHEN** the last requirement of a main spec ends in an unclosed fence, and a delta modifies that requirement
- **THEN** `validate <id>` and `archive <id> --yes` exit 1 naming the main spec, the line and `code fence`, no file changes

#### Scenario: Archive of such a change
- **WHEN** `solo-sdd archive <id> --yes` runs on it
- **THEN** it exits 1, the main specs and the change folder keep their bytes

#### Scenario: A closed fence
- **WHEN** the fence is closed by a fence of the same sign, of equal or of greater length
- **THEN** no error about the fence
