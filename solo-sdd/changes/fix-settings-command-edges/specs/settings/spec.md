## MODIFIED Requirements

### Requirement: Config command
`solo-sdd config list` SHALL print every key, its value in effect and its source (`file`, `AGENTS.md`, `project.md`, `mode`, `default`). `get <key>` SHALL print the value on stdout and `source: <source>` on stderr. `set <key> <value>` and `unset <key>` SHALL change only that line and keep comments and order. A wrong key or value SHALL be refused with exit 1 and the allowed keys or values.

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
- **WHEN** the owner runs `solo-sdd config set delivery.base` with a value holding a vertical tab
- **THEN** the command exits 1 naming the key and the reason, with no traceback, and the file is unchanged

#### Scenario: A control character in a value
- **WHEN** the settings file holds a value with an escape character
- **THEN** `config list` and `config get` print it escaped, never raw

### Requirement: Ignore command
`solo-sdd ignore` SHALL print each `!` item of `git.ignore` and each other item no rule of the repository's `.gitignore` files outside its block hides (not `.git/info/exclude` or global excludes); `--write` SHALL put them between `# solo-sdd:begin` and `# solo-sdd:end` of the root `.gitignore` (no file or block: created; an empty list removes the block), other bytes kept. A tracked path of a hiding item SHALL be named with a shell-quoted `git rm --cached -r -- <path>` and stay tracked.

#### Scenario: A repeated write
- **WHEN** `solo-sdd ignore --write` runs twice
- **THEN** the second run prints `no change`, and every listed line occurs once

#### Scenario: A rule already hides it
- **WHEN** `.gitignore` has `.claude/` outside the block
- **THEN** the block has no `.claude/worktrees/` line

#### Scenario: A global rule does not count
- **WHEN** the global excludes file hides `.env` and the project's `.gitignore` does not
- **THEN** after `solo-sdd ignore --write` the block has `.env`

#### Scenario: A tracked file becomes ignored
- **WHEN** `git.ignore` names `docs/waiting.md` and git tracks it
- **THEN** the output names `git rm --cached -r -- docs/waiting.md`, `git ls-files docs/waiting.md` still lists it

#### Scenario: A tree in a subfolder
- **WHEN** the `solo-sdd/` tree of the project sits in `app/` of the repository, and `app/solo-sdd/config` sets `git.ignore`
- **THEN** `solo-sdd ignore` run in `app/` prints the items of that setting

### Requirement: Settings file
Project settings SHALL live in `solo-sdd/config`, one `key: value` per line, `#` starting a comment, list values separated by commas. A missing file SHALL mean all defaults. A line that is not `key: value` or names an unknown key SHALL make the `config` command and the scripts fail with the file, the line number and the reason; the hooks SHALL use the defaults and log it (fail-open).

#### Scenario: A list value
- **WHEN** a registered key takes a list and the file has it as `staging, main`
- **THEN** `solo-sdd config get` of that key prints `staging, main`

#### Scenario: A broken file in a hook
- **WHEN** the file has a broken line and the `stop` hook runs
- **THEN** the hook uses the defaults and writes the reason to `~/.claude/hook-state/errors.log`

#### Scenario: A broken line
- **WHEN** line 4 is `delivery.mode pr` without a colon
- **THEN** `solo-sdd config list` exits 1 and names `solo-sdd/config:4`

#### Scenario: A symlinked settings file
- **WHEN** `solo-sdd/config` is a symlink, dangling or to a file outside the tree
- **THEN** `config set` refuses with exit 1 naming the link, and no file outside the tree is written
