## MODIFIED Requirements

### Requirement: Escaped setting output
`solo-sdd config` SHALL print no unprintable character raw, the ends of its own output lines aside: in what `list`, `get`, `describe`, `set` and `unset` print, errors included, it SHALL stand as an escape (`\x1b` for ESC), the form the settings screen uses; in `list --json` as the JSON escape, so the parsed value is the value of the file. A printable value SHALL be printed as it is, a refused one cut (A refused value is shown short and escaped).

#### Scenario: An escape character in a value
- **WHEN** `AGENTS.md` has the item `PR title: main`, directly followed by an ESC character and `x`, under `## Delivery`, and `solo-sdd/config` does not set `delivery.pr-title`
- **THEN** `config list`, `config get delivery.pr-title` and `config describe delivery.pr-title` print `main\x1bx`, `config list --json` has `main\u001bx`, and no output holds the ESC character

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

#### Scenario: Two values of a branch name at init
- **WHEN** `solo-sdd init --yes` gets `--set delivery.base=` twice, first with `m` and 40,000 letters, then with `b`
- **THEN** it prints `delivery.base given twice`, the first 200 characters of the first value, `...` and `b`; with an ESC after the `m` the first value is refused by itself, cut and escaped

## ADDED Requirements

### Requirement: Unprintable characters in names and paths
A value of a branch name, path or path list key that holds a character `str.isprintable` calls unprintable SHALL be refused as a wrong value: by `config set`, on the settings screen and, as a broken line with its number, by every reader of `solo-sdd/config`. The message shows the character as its escape; for a line separator or text that is not UTF-8 it names that reason too, as Config command requires.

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
- **WHEN** `config set delivery.base` gets `main`, an ESC and `x`
- **THEN** exit 1, the value is shown as `main\x1bx`, and the file is unchanged

#### Scenario: An escape character on the settings screen
- **WHEN** the `Owner only:` item of `AGENTS.md` holds `a`, an ESC and `b`, and the person opens `delivery.owner-only` on the settings screen and presses Enter on that value
- **THEN** a message names the key and shows `a\x1bb`, and there is no unsaved edit

#### Scenario: A line separator in a branch name
- **WHEN** `config set delivery.base` gets `main`, a vertical tab and `x`
- **THEN** exit 1, the message names the key and `line separator` and shows `main\x0bx`, and the file is unchanged

#### Scenario: Accented letters
- **WHEN** `config set worktree.paths "docs/caf\u00e9.md, docs/cafe\u0301.md"` runs with the letters themselves
- **THEN** exit 0 and `config get worktree.paths` prints both paths

### Requirement: Long runs of asterisks in the ignore list
The check of a `git.ignore` item against the process paths SHALL take a run of asterisks inside a name as one and consecutive `**` parts as one, as git matches them, so its time does not grow with the length of the run, a run of `*?` pairs included. The item SHALL be kept and written as the owner spelled it.

#### Scenario: Forty asterisks
- **WHEN** the config holds `git.ignore: ` with 40 asterisks and an `x`, and `config get git.ignore` runs
- **THEN** it prints the item unchanged and exits 0 with at most 1 s more CPU time than the same command with `git.ignore: *x`

#### Scenario: Forty double-asterisk parts
- **WHEN** the item is `**/` 40 times and then `x`
- **THEN** the same

#### Scenario: Pairs against a long name
- **WHEN** an open change has a name of 40 letters `n`, and `config set git.ignore` gets `*?` 10 times and then `x`
- **THEN** exit 0 with at most 1 s more CPU time than the same command with `*x`

#### Scenario: A long run that hides the rules
- **WHEN** `config set git.ignore` gets 40 asterisks and `.md`
- **THEN** exit 1 names the item and `AGENTS.md`, as for `*.md`

### Requirement: A settings file that is not UTF-8
Every reader of `solo-sdd/config` SHALL refuse a file that is not UTF-8 with the message `solo-sdd/config: not UTF-8` in place of the decoder's text; a command exits 1 and writes nothing, the settings screen opens read-only as for a broken line, a hook uses the defaults and writes that message to `~/.claude/hook-state/errors.log`. Only `sdd-worktree.py remove` names it and goes on (Kept list without settings).

#### Scenario: Two wrong bytes
- **WHEN** the config holds `delivery.base: ` and the bytes ff fe, and `config list`, `config get delivery.base`, `config set mode team`, `ignore --write`, `validate --all`, `init --yes`, `review-rules` or `sdd-pr.py merge` runs
- **THEN** each exits 1 with a line that has `solo-sdd/config` and `not UTF-8` and no `codec`, and no file changes

#### Scenario: A project without its tree
- **WHEN** the same config is the only file of `solo-sdd/`, and `init --yes` runs
- **THEN** it exits 1 with that message before the first write: no other file or folder appears

#### Scenario: The settings screen
- **WHEN** the settings screen opens on the same config
- **THEN** it shows `solo-sdd/config: not UTF-8`, and Enter edits nothing

#### Scenario: The file breaks while the screen is open
- **WHEN** the settings screen holds an unsaved edit, the config on disk gets the bytes ff fe, and the person saves
- **THEN** the message has `solo-sdd/config: not UTF-8` and `nothing written` in place of the change on disk, the edit stays, the file keeps its bytes

#### Scenario: A hook
- **WHEN** the same config lies in a project and the `stop` hook runs there
- **THEN** the hook uses the defaults, and `errors.log` gets a line with `solo-sdd/config: not UTF-8`
