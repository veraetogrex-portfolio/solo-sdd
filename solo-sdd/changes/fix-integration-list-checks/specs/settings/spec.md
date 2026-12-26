## MODIFIED Requirements

### Requirement: Config command
`solo-sdd config list` SHALL print every key, its value in effect and its source (`file`, `AGENTS.md`, `project.md`, `mode`, `default`). `get <key>` SHALL print the value on stdout and `source: <source>` on stderr. `set <key> <value>` and `unset <key>` SHALL change only that line of `solo-sdd/config` and keep comments and order. A wrong key or value SHALL be refused with exit 1 and the allowed keys or values.

#### Scenario: Set keeps the rest
- **WHEN** the file has a comment line and two keys, and `config set dispatch.limit 3` runs
- **THEN** only the `dispatch.limit` line changes; the comment and the other key keep their bytes

#### Scenario: A wrong value
- **WHEN** `config set delivery.mode cloud` runs
- **THEN** exit 1, the message lists `local, pr`, the file is unchanged

#### Scenario: Get names the source
- **WHEN** there is no `solo-sdd/config`, and `AGENTS.md` has `## Delivery` with `- Mode: pr`
- **THEN** `config get delivery.mode` prints `pr` on stdout and `source: AGENTS.md` on stderr

#### Scenario: A value the file cannot hold
- **WHEN** `config set delivery.base` runs with `main`, a vertical tab and `x`, or `config set delivery.owner-only` with `a`, a vertical tab and `delivery.mode:pr` (a second setting line once the file is read)
- **THEN** exit 1, the message names the key and `line separator` with no traceback, and the file is unchanged; the same for every other character the file's reader ends a line at (each break of `str.splitlines`), and with `not UTF-8` for a byte that is not UTF-8 text; `init --set` refuses the same values before it creates a file
