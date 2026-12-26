## MODIFIED Requirements

### Requirement: Archived status exit codes
In the `VALIDATE` and `TESTS` values of an `archived` status, after the first ` -> ` (without it, at the start) there SHALL be a zero exit and then the line end, a space, `;`, `,` or `)`, and no non-zero exit SHALL stand after the first ` -> ` (without it, anywhere). The words of an exit are those of "Words of an exit". `exit 01`, `exit 0x`, `exit 0(x)` SHALL NOT be accepted.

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

## ADDED Requirements

### Requirement: Words of an exit
In "Archived status exit codes" an exit SHALL be one of three forms, in any letter case, then the number, with an optional `:` or `=` and an optional opening bracket, quote or backquote before it: (a) `exit`, `exits` or `exited`, alone or with `code`, `status`, `with`, `with code` or `with status`; (b) `return code`, `returncode` or `rc`; (c) `code` right after an arrow. A word that only ends or starts with these letters (`src 1`, `arc=1`, `exitcodes.py 1`) is none.

#### Scenario: More words of a failure
- **WHEN** `TESTS` is `a -> exit 0; b exits 1`, `a -> exit 0 (rc=1)`, `a -> exit 0; b return code 1`, `a -> exit 0; b returncode: 1` `a -> exit 0; b exited (1)`, `a -> exit 0; b exited with status 1` or `a -> exit 0; b exit "1"`
- **THEN** the hook refuses the handback and names TESTS

#### Scenario: More words of a zero
- **WHEN** `TESTS` is `a -> rc=0`, `a -> return code 0 (250 files)` or `a -> exits 0; b exited (0)`
- **THEN** the field is accepted

#### Scenario: Letters inside another word
- **WHEN** `TESTS` is `a -> exit 0 (src 1 file, arc=1, 3 returned 1 row)`
- **THEN** the field is accepted

#### Scenario: A count after the word
- **WHEN** `TESTS` is `a -> exit 0 (exited 3 workers)`
- **THEN** the hook refuses: a count reads as a code, and the note is reworded

### Requirement: The refusal quotes the exit
When a non-zero exit is the reason of a refusal, the message SHALL name the field and hold `read as a non-zero exit: «<words>»` with the words the hook read as that exit.

#### Scenario: The words in the message
- **WHEN** `TESTS` is `a -> exit 0 (exited 3 workers)`
- **THEN** the message names TESTS and holds `read as a non-zero exit: «exited 3»`
