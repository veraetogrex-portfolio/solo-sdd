## MODIFIED Requirements

### Requirement: Escaped setting output
`solo-sdd config` SHALL print no unprintable character raw, the ends of its own output lines aside: in what `list`, `get`, `describe`, `set` and `unset` print, errors included, it SHALL stand as an escape (`\x1b` for ESC), the form the settings screen uses; in `list --json` as the JSON escape, so the parsed value is the value of the file. A printable value SHALL be printed as it is, a refused one cut (A refused value is shown short and escaped).

#### Scenario: An escape character in a value
- **WHEN** `AGENTS.md` has the item `PR title: main`, directly followed by an ESC character and `x`, under `## Delivery`, and `solo-sdd/config` does not set `delivery.pr-title`
- **THEN** `config list`, `config get delivery.pr-title` and `config describe delivery.pr-title` print `main\x1bx`, `config list --json` has `main\u001bx`, and no output holds the ESC character

## ADDED Requirements

### Requirement: Unprintable characters in names and paths
A value of a branch name, path or path list key that holds a character `str.isprintable` calls unprintable SHALL be refused as a wrong value: by `config set`, on the settings screen and, as a broken line with its number, by every reader of `solo-sdd/config`. The message shows the character as its escape.

#### Scenario: A NUL in the base branch
- **WHEN** `solo-sdd/config` holds `delivery.base: ma\x00in` with a real NUL, and `config get delivery.base`, `review-rules` or `sdd-pr.py merge` reads it
- **THEN** exit 1 with a line that has `solo-sdd/config:1:` and shows `ma\x00in`, no traceback, no merge request

#### Scenario: A NUL in a checklist file
- **WHEN** the config holds `checklist.x.file: a\x00b.md` with a real NUL
- **THEN** the same refusal names `checklist.x.file`

#### Scenario: An escape character in the ignore list
- **WHEN** the config holds `git.ignore: build\x1b[31mx` with a real ESC, and `solo-sdd ignore` runs
- **THEN** exit 1, the output has no ESC byte, `.gitignore` is unchanged

#### Scenario: An escape character on the way in
- **WHEN** `config set delivery.base` gets `main`, an ESC and `x`, or the same value is typed for that key on the settings screen
- **THEN** exit 1, on the screen a message, with the value shown as `main\x1bx`, and the file is unchanged

#### Scenario: Letters of any language
- **WHEN** `config set worktree.paths "docs/caf\u00e9.md, docs/cafe\u0301.md"` runs with the letters themselves
- **THEN** exit 0 and `config get worktree.paths` prints both paths

### Requirement: Long runs of asterisks in the ignore list
The check of a `git.ignore` item against the process paths SHALL take a run of asterisks inside a name as one and consecutive `**` parts as one, as git matches them, so its time does not grow with the length of the run. The item SHALL be kept and written as the owner spelled it.

#### Scenario: Forty asterisks
- **WHEN** the config holds `git.ignore: ` with 40 asterisks and an `x`, and `config get git.ignore` runs
- **THEN** it prints the item unchanged and exits 0 within 1 s of CPU time over the same command with `git.ignore: *x`

#### Scenario: Forty double-asterisk parts
- **WHEN** the item is `**/` 40 times and then `x`
- **THEN** the same

#### Scenario: A long run that hides the rules
- **WHEN** `config set git.ignore` gets 40 asterisks and `.md`
- **THEN** exit 1 names the item and `AGENTS.md`, as for `*.md`

### Requirement: A settings file that is not UTF-8
Every reader of `solo-sdd/config` SHALL refuse a file that is not UTF-8 with the message `solo-sdd/config: not UTF-8` in place of the decoder's text; a command exits 1 and writes nothing, the settings screen opens read-only as for a broken line, a hook uses the defaults and writes that message to `~/.claude/hook-state/errors.log`.

#### Scenario: Two wrong bytes
- **WHEN** the config holds `delivery.base: ` and the bytes ff fe, and `config list`, `config get delivery.base`, `config set mode team`, `ignore --write`, `validate --all`, `init --yes`, `review-rules` or `sdd-pr.py merge` runs
- **THEN** each exits 1 with a line that has `solo-sdd/config` and `not UTF-8` and no `codec`, and no file changes

#### Scenario: A hook
- **WHEN** the same config lies in a project and the `stop` hook runs there
- **THEN** the hook uses the defaults, and `errors.log` gets a line with `solo-sdd/config: not UTF-8`
