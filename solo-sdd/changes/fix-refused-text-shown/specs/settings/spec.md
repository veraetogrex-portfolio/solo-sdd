## ADDED Requirements

### Requirement: A refused value is shown short and escaped
Every message about a refused line or value of `solo-sdd/config` or `AGENTS.md`, of the package and of the scripts in `global/`, SHALL hold at most the first 200 characters of that text, counted before escaping, and then `...`, with every non-printable character written as an escape. A number longer than 9 digits SHALL be refused before it is converted. No refused value SHALL end a command with a traceback.

#### Scenario: A control character in a script's message
- **WHEN** `solo-sdd/config` has the line `bad<ESC>[31mline`, and `sdd-pr.py merge` reads the settings
- **THEN** it exits 1 and its output holds `bad\x1b[31mline` as text and no ESC character

#### Scenario: A long refused value
- **WHEN** `integrations:` holds a refused value of 40,000 characters
- **THEN** the message shows its first 200 characters and then `...`, and the SessionStart context holds the last line of the project's `AGENTS.md`

#### Scenario: A number of 10 digits
- **WHEN** `solo-sdd config set dispatch.limit 1000000000` runs
- **THEN** it prints that the key takes a number, exits 1, the file is unchanged

#### Scenario: A number of 5,000 digits
- **WHEN** `solo-sdd config set dispatch.limit` gets 5,000 digits on Python 3.11 or later
- **THEN** it prints that the key takes a number, exits 1, no traceback

#### Scenario: AGENTS.md that is not UTF-8
- **WHEN** `solo-sdd migrate-agents` runs where `AGENTS.md` holds the byte 0xFF
- **THEN** it prints one line that names `AGENTS.md` and `UTF-8`, exits 1, and the file keeps its bytes

## MODIFIED Requirements

### Requirement: Escaped setting output
`solo-sdd config` SHALL never print a character that is not printable raw, the ends of its own output lines aside: in what `list`, `get`, `describe`, `set` and `unset` print, errors included, it SHALL stand as an escape (`\x1b` for ESC), the form the settings screen uses; in `list --json` as the JSON escape. A printable value SHALL be printed as it is, except a refused one in an error (A refused value is shown short and escaped).

#### Scenario: An escape character in a value
- **WHEN** `solo-sdd/config` has `delivery.base: main`, directly followed by an ESC character and `x`
- **THEN** `config list`, `config get delivery.base` and `config describe delivery.base` print `main\x1bx`, `config list --json` has `main\u001bx`, and no output holds the ESC character
