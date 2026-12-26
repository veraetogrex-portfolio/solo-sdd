## ADDED Requirements

### Requirement: A refused value is shown short and escaped
Every message about a refused line or value of `solo-sdd/config`, `AGENTS.md` or `solo-sdd/project.md`, of the package and of the scripts in `global/`, SHALL hold at most the first 200 characters of that text, counted before escaping, then `...` when it was cut, with every non-printable character escaped in the form of the settings screen. No refused line or value SHALL end a command with a traceback, nor an `AGENTS.md` that is not UTF-8 `migrate-agents`.

#### Scenario: A control character in a script's message
- **WHEN** `solo-sdd/config` has the line `bad<ESC>[31mline`, and `sdd-pr.py merge` reads the settings
- **THEN** it exits 1 and its output holds `bad\x1b[31mline` as text and no ESC character

#### Scenario: A long refused value
- **WHEN** `integrations:` holds a refused value of 40,000 characters
- **THEN** the message shows its first 200 characters and then `...`, and the SessionStart context of a session started after a hook logged that refusal holds the last line of the project's short `AGENTS.md`

#### Scenario: AGENTS.md that is not UTF-8
- **WHEN** `solo-sdd migrate-agents` runs where `AGENTS.md` holds the byte 0xFF
- **THEN** it prints one line that names `AGENTS.md` and `UTF-8`, exits 1, and the file keeps its bytes

### Requirement: A long name with no folder in the session context
The session context SHALL show a name in `integrations` with no folder cut as a refused value is (A refused value is shown short and escaped).

#### Scenario: A long name with no folder
- **WHEN** `integrations:` holds an allowed name of 40,000 letters with no folder, and a session starts
- **THEN** the context names its first 200 characters and then `...`, and holds the last line of the project's short `AGENTS.md`

### Requirement: A long number is refused
A whole number of a setting, alone or an item of a list, with more than 9 digits, leading zeros not counted, SHALL be refused before it is converted, and the message SHALL name the limit of 9 digits.

#### Scenario: A number of 10 digits
- **WHEN** `solo-sdd config set dispatch.limit 1000000000` runs
- **THEN** it prints that the key takes a number, exits 1, the file is unchanged

#### Scenario: A number of 5,000 digits
- **WHEN** `solo-sdd config set dispatch.limit` gets 5,000 digits on Python 3.11 or later
- **THEN** it prints that the key takes a number, exits 1, no traceback

#### Scenario: A long number in a list
- **WHEN** `solo-sdd config set ui.widths` gets `390, 1000000000`, or `390,` and 5,000 digits
- **THEN** it prints that the key takes numbers, exits 1, no traceback, the file is unchanged

#### Scenario: Leading zeros
- **WHEN** `solo-sdd config set dispatch.limit` gets 5,000 zeros and then `3`, on any Python
- **THEN** it writes `dispatch.limit: 3`

## MODIFIED Requirements

### Requirement: Escaped setting output
`solo-sdd config` SHALL print no unprintable character raw, the ends of its own output lines aside: in what `list`, `get`, `describe`, `set` and `unset` print, errors included, it SHALL stand as an escape (`\x1b` for ESC), the form the settings screen uses; in `list --json` as the JSON escape, so the parsed value is the value of the file. A printable value SHALL be printed as it is, a refused one cut (A refused value is shown short and escaped).

#### Scenario: An escape character in a value
- **WHEN** `solo-sdd/config` has `delivery.base: main`, directly followed by an ESC character and `x`
- **THEN** `config list`, `config get delivery.base` and `config describe delivery.base` print `main\x1bx`, `config list --json` has `main\u001bx`, and no output holds the ESC character
