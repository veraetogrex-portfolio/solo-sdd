## ADDED Requirements

### Requirement: Archive of the named change
The handback hook SHALL refuse an `archived` status whose ARCHIVE folder is not named `<YYYY-MM-DD>-<CHANGE>`, naming both fields.

#### Scenario: The archive of another change
- **WHEN** CHANGE is `add-b`, and ARCHIVE is the existing folder `solo-sdd/changes/archive/2026-12-01-add-a`
- **THEN** the hook refuses and names ARCHIVE and `add-b`

#### Scenario: Its own archive
- **WHEN** ARCHIVE is the existing folder `solo-sdd/changes/archive/2026-12-01-add-b`
- **THEN** the field passes

## MODIFIED Requirements

### Requirement: Archived status exit codes
In the `VALIDATE` and `TESTS` values of an `archived` status, after the first ` -> ` (without it, at the start) there SHALL be a zero exit and then the line end, a space, `;`, `,` or `)`, and no non-zero exit SHALL follow an arrow. An exit is `exit`, `exited`, `exit code`, `exit status`, `exited with`, `exited with code`, or `code` right after an arrow, an optional `:` and the number. `exit 01`, `exit 0x`, `exit 0(x)` SHALL NOT be accepted; notes and other commands after the code are allowed.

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

#### Scenario: A zero in words
- **WHEN** the status has `TESTS: a -> exited 0 (b exit code 0, 250 files)`
- **THEN** the field is accepted
