## MODIFIED Requirements

### Requirement: Status comparison
In `accept` the `VALIDATE` field SHALL match on exit code 0, and the `LIVE` field on code 0 if the text after ` -> `, trimmed, is contained in the command output (stdout and stderr together), both with every run of whitespace collapsed to one space. For every mismatch the script prints a line: the field, the command, stated, got, with the last three output lines as printed, after one line `… earlier lines cut` when the output had more lines.

#### Scenario: An exit code under a pipe
- **WHEN** the `LIVE` command ends with code 1 and prints the expected text
- **THEN** code 1, the line names `LIVE`, the stated output and code 1

#### Scenario: Different output
- **WHEN** the `LIVE` command ends with code 0, but the output lacks the text after ` -> `
- **THEN** code 1, the line names the stated text and the last three output lines

#### Scenario: Extra spaces in the output
- **WHEN** the `LIVE` command ends with code 0 and prints `Tests  19 passed` with two spaces, and the stated text is `Tests 19 passed`
- **THEN** the field matches

#### Scenario: A long failure output
- **WHEN** the `VALIDATE` command prints the numbers 1 to 500 and ends with code 1
- **THEN** after the mismatch line come `… earlier lines cut`, `498`, `499` and `500`, and no `497`

#### Scenario: One line over the limit
- **WHEN** the `VALIDATE` command prints four lines `a` to `d` and ends with code 1
- **THEN** after the mismatch line come `… earlier lines cut`, `b`, `c` and `d`

#### Scenario: A short failure output
- **WHEN** the `VALIDATE` command prints three lines and ends with code 1
- **THEN** the three lines follow the mismatch line and no `… earlier lines cut` line is printed
