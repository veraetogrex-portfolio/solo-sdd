## ADDED Requirements

### Requirement: Doctor Claude config folder
`solo-sdd doctor` SHALL print a `claude-config-dir` line about the `CLAUDE_CONFIG_DIR` environment variable: `ok` when it is unset, empty, or names the folder `~/.claude` after resolving links and does not start with `~`; otherwise `warn`, or `fail` when solo-sdd hooks are connected (`_hooks` in the state). The check SHALL read no settings file and change no file.

#### Scenario: Variable unset
- **WHEN** `CLAUDE_CONFIG_DIR` is not set
- **THEN** the line is `ok claude-config-dir: ~/.claude`

#### Scenario: Empty value
- **WHEN** `CLAUDE_CONFIG_DIR` is set to the empty text
- **THEN** the line is `ok claude-config-dir: ~/.claude`

#### Scenario: A link to the same folder
- **WHEN** `CLAUDE_CONFIG_DIR` names a symbolic link to `~/.claude`
- **THEN** the line starts with `ok claude-config-dir:`

#### Scenario: Another folder with hooks connected
- **WHEN** every other `doctor` row is `ok`, `CLAUDE_CONFIG_DIR` is `/tmp/cc-alt` and solo-sdd hooks are connected
- **THEN** the line starts with `fail claude-config-dir:` and `doctor` exits with code 1

#### Scenario: Another folder without hooks
- **WHEN** every other `doctor` row is `ok`, `CLAUDE_CONFIG_DIR` is `/tmp/cc-alt` and solo-sdd hooks are not connected
- **THEN** the line starts with `warn claude-config-dir:` and `doctor` exits with code 0

#### Scenario: A broken settings file
- **WHEN** `CLAUDE_CONFIG_DIR` is `/tmp/cc-alt` and `~/.claude/settings.json` is not valid JSON
- **THEN** the `claude-config-dir` line is the same as with a valid file

### Requirement: Doctor Claude config folder detail
A `warn` or `fail` `claude-config-dir` line SHALL name the value as written, with control characters escaped (`\n`), and say that since Claude Code 2.1.348 it loads neither `~/.claude/settings.json`, where solo-sdd connects its hooks, nor `~/.claude/CLAUDE.md`, where the global rules go. A value starting with `~` SHALL count as another folder, as Claude Code takes it as written, and the line SHALL add `~ is not expanded`.

#### Scenario: The files named
- **WHEN** `CLAUDE_CONFIG_DIR` is `/tmp/cc-alt`
- **THEN** the line holds `CLAUDE_CONFIG_DIR=/tmp/cc-alt`, `~/.claude/settings.json` and `~/.claude/CLAUDE.md`

#### Scenario: A tilde value
- **WHEN** `CLAUDE_CONFIG_DIR` is the text `~/.claude`, with the tilde not expanded by the shell
- **THEN** the line is `warn` or `fail`, holds `CLAUDE_CONFIG_DIR=~/.claude` and `~ is not expanded`

#### Scenario: A newline in the value
- **WHEN** `CLAUDE_CONFIG_DIR` is `/tmp/a` and a newline and `b`
- **THEN** `doctor` prints the line as one line holding `CLAUDE_CONFIG_DIR=/tmp/a\nb`
