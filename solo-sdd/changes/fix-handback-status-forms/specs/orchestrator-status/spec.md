## MODIFIED Requirements

### Requirement: Archived status archive evidence
For `STATUS: archived` the check SHALL require: the `ARCHIVE` folder (a path relative to `WORKTREE` or absolute) exists inside `solo-sdd/changes/archive/` of this folder and is named `<YYYY-MM-DD>-<CHANGE>`, else the refusal names both fields, and `solo-sdd/changes/<CHANGE>` is absent there; the main project folder (the shared `.git` of `WORKTREE`) has no file `solo-sdd/changes/<CHANGE>/CLAIM`.

#### Scenario: The archive path
- **WHEN** `ARCHIVE` is given as a path relative to `WORKTREE` or as an absolute path
- **THEN** both kinds are accepted

#### Scenario: An archive outside the archive folder
- **WHEN** the `ARCHIVE` folder lies outside `solo-sdd/changes/archive/` of the `WORKTREE` folder
- **THEN** the check refuses

#### Scenario: The archive of another change
- **WHEN** CHANGE is `add-b`, and ARCHIVE is the existing folder `solo-sdd/changes/archive/2026-12-01-add-a`
- **THEN** the hook refuses and names ARCHIVE and `add-b`

#### Scenario: Its own archive
- **WHEN** CHANGE is `add-b`, and ARCHIVE is the existing folder `solo-sdd/changes/archive/2026-12-01-add-b`
- **THEN** the field passes: of the date only its digits and hyphens are checked

### Requirement: Archived status exit codes
In the `VALIDATE` and `TESTS` values of an `archived` status, after the first ` -> ` (without it, at the start) there SHALL be a zero exit and then the line end, a space, `;`, `,` or `)`, and no non-zero exit SHALL stand after the first ` -> ` (without it, anywhere). An exit is `exit`, `exited`, `exit code`, `exit status`, `exited with`, `exited with code`, or `code` right after an arrow, an optional `:` or `=` and the number. `exit 01`, `exit 0x`, `exit 0(x)` SHALL NOT be accepted.

#### Scenario: A code without an arrow
- **WHEN** `VALIDATE: exit 0`
- **THEN** the field is accepted: without ` -> ` the code is looked for at the start of the value

#### Scenario: Codes that look like zero
- **WHEN** after ` -> ` there is `exit 01`, `exit 0x` or `exit 0(x)`
- **THEN** the field is not accepted

#### Scenario: Another code in another entry
- **WHEN** `TESTS: build -> failed (exit 1)` or `VALIDATE: solo-sdd validate -> exit: 1`
- **THEN** the check refuses

#### Scenario: A second command failed
- **WHEN** the status has `TESTS: a -> exit 0; b -> exited 1` or `TESTS: a -> exit 0; b -> code 1`
- **THEN** the hook refuses the handback and names TESTS

#### Scenario: A note with a failure
- **WHEN** the status has `VALIDATE: solo-sdd validate --all -> exit 0, exit code 1`
- **THEN** the hook refuses and names VALIDATE

#### Scenario: A failure without an arrow
- **WHEN** the status has `VALIDATE: exit 0, exit code 1` or `VALIDATE: exit 0; solo-sdd validate exited 1`
- **THEN** the hook refuses and names VALIDATE

#### Scenario: A zero in words
- **WHEN** the status has `TESTS: a -> exited 0 (b exit code 0, 250 files)`
- **THEN** the field is accepted: notes and other commands after the code are allowed

#### Scenario: Other spellings of a failure
- **WHEN** the status has `TESTS: a -> exit 0 -> EXIT 1`, the same with a tab before the `1`, or `TESTS: a -> exit 0 -> exit=1`
- **THEN** the hook refuses and names TESTS
