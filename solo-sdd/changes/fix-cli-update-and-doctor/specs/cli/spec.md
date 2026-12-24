## MODIFIED Requirements

### Requirement: Status and update
`solo-sdd update` SHALL repeat the deployment from the current `ROOT` and print as the last line the update command of the package itself for the way it was installed (`uv tool upgrade solo-sdd`, `pipx upgrade solo-sdd`, `npm update -g solo-sdd`, `git pull` in a clone, otherwise `python3 -m pip install --upgrade solo-sdd`); this line is printed even with exit code 1.

#### Scenario: Update from uv
- **WHEN** the package is installed with `uv tool install`
- **THEN** the last line of `update` is `uv tool upgrade solo-sdd`

#### Scenario: Update with other installation ways
- **WHEN** the package is installed through pipx, through npm, runs from a clone or is installed otherwise
- **THEN** the last line of `update` is respectively `pipx upgrade solo-sdd`, `npm update -g solo-sdd`, `git pull` in the clone, otherwise `python3 -m pip install --upgrade solo-sdd`

#### Scenario: A broken state
- **WHEN** `state.json` holds `{broken` and the owner runs `solo-sdd update`
- **THEN** the output has `fail state: ...` and, as its last line, the upgrade command, and the exit code is 1

#### Scenario: A broken deployment map
- **WHEN** `targets.json` names a skill that is not in its skills and the owner runs `solo-sdd update`
- **THEN** the output has `fail targets.json: ...` and, as its last line, the upgrade command, and the exit code is 1

### Requirement: Doctor rules size
`solo-sdd doctor` SHALL sum the bytes of the project instructions Codex loads in the current folder — from the git root down to it, per folder the first existing file of `AGENTS.override.md`, `AGENTS.md` and the plain file names from `project_doc_fallback_filenames`, unless it is blank — and compare the sum with `project_doc_max_bytes` from `$CODEX_HOME/config.toml`, 32768 when unset. The global file in `$CODEX_HOME` is outside this budget.

#### Scenario: Default limit passed
- **WHEN** `config.toml` has no `project_doc_max_bytes` and the project files sum to 33,000 bytes
- **THEN** the line starts with `fail rules-size:`, says that Codex drops everything after 32768 bytes, and the exit code is 1

#### Scenario: Raised limit
- **WHEN** `config.toml` sets `project_doc_max_bytes = 65536` and the project files sum to 33,000 bytes
- **THEN** the line starts with `ok rules-size:`

#### Scenario: Close to the limit
- **WHEN** the project files sum to 80% of the limit or more, up to the limit itself
- **THEN** the line starts with `warn rules-size:`

#### Scenario: Global file outside the budget
- **WHEN** the global `AGENTS.md` is 30,000 bytes and the project files sum to 3,000 bytes
- **THEN** the line starts with `ok rules-size: 3000 of 32768 bytes`

#### Scenario: Override and fallback
- **WHEN** a folder holds both `AGENTS.override.md` and `AGENTS.md`, and another folder holds only a file named in `project_doc_fallback_filenames`
- **THEN** only `AGENTS.override.md` is counted for the first folder and the fallback file for the second

#### Scenario: Fallback entry that is not a file name
- **WHEN** `project_doc_fallback_filenames` holds an empty name, `.`, `..` or a name with `/`
- **THEN** that entry is ignored

#### Scenario: Blank project file
- **WHEN** a project folder holds an `AGENTS.override.md` that is empty or only whitespace and a non-empty `AGENTS.md`
- **THEN** nothing is counted for that folder

#### Scenario: Blank global override
- **WHEN** `$CODEX_HOME/AGENTS.override.md` is empty or only whitespace and `$CODEX_HOME/AGENTS.md` is not
- **THEN** `$CODEX_HOME/AGENTS.md` is named as the global file

#### Scenario: No Codex instructions
- **WHEN** no project file and no global file is found
- **THEN** the line is `ok rules-size: no Codex instructions found`

#### Scenario: Project instructions disabled
- **WHEN** `config.toml` sets `project_doc_max_bytes = 0`
- **THEN** the line starts with `warn rules-size:` and says that Codex loads no project instructions

#### Scenario: Outside a git repository
- **WHEN** `doctor` runs in a folder without a git root
- **THEN** only the current folder's file is counted

#### Scenario: Unreadable config
- **WHEN** `$CODEX_HOME/config.toml` is not valid TOML (without `tomllib`, except the errors its reader does not notice), or the two keys have values of the wrong type
- **THEN** the limit is 32768 without fallback names and the line says `config.toml unreadable`

#### Scenario: Broken TOML without tomllib
- **WHEN** Python has no `tomllib`, `config.toml` sets `project_doc_max_bytes = 65536` and has the line `foo = [broken`, and the project files sum to 33,000 bytes
- **THEN** the limit is 32768, the line names `config.toml unreadable`, and it starts with `fail rules-size:`

#### Scenario: Valid TOML without tomllib
- **WHEN** Python has no `tomllib`, `config.toml` is valid TOML and each of its lines is blank, a comment, a table header or part of a `key = value` whose quotes and brackets close on the same or a later line, such as a nested array over several lines or a multi-line string with a line that starts with `[`, both before `project_doc_max_bytes = 65536`, with a table after it that holds a key of the same name
- **THEN** the limit is the top-level 65536, the key inside the table is ignored, and the line does not say `config.toml unreadable`

#### Scenario: Invalid value or repeated key without tomllib
- **WHEN** Python has no `tomllib` and `config.toml` has a bare value that is no TOML literal (`foo = bar`) or a key set twice in one table
- **THEN** the limit is 32768 and the line names `config.toml unreadable`

#### Scenario: Errors the reader without tomllib does not notice
- **WHEN** Python has no `tomllib` and the only TOML error of `config.toml` is outside the two keys and inside brackets that close (`foo = [bar baz]`), a value out of range (`2026-13-01`), or a table that repeats or conflicts with an earlier table or key
- **THEN** the two keys are read as if the file were valid, instead of `config.toml unreadable`

### Requirement: Doctor setup checks
`solo-sdd doctor` SHALL also check and print one line `ok|warn|fail <what>: <detail>` each: if `_hooks` exists, the hook entries other than the `PreSkillShellCommand` one are in place (otherwise `fail`), if not, `ok hooks: not connected`; `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` at least 2 (lower or unset: `warn` with `solo-sdd install --hooks`); `_source` matches the current `ROOT` (otherwise or if missing: `warn`); `gh` (missing: `warn`: needed for `ship` and `spec-dispatch`).

#### Scenario: Hooks
- **WHEN** `_hooks` is in the state, but the hook entries are not in place, or there is no `_hooks`
- **THEN** in the first case `fail`, in the second `ok hooks: not connected`

#### Scenario: The skill shell entry removed by hand
- **WHEN** `_hooks` recorded the `PreSkillShellCommand` entry, the owner removed it from `~/.claude/settings.json`, and every other entry is in place
- **THEN** the `hooks` row is `ok hooks: in place`, and the `skill shell guard` row reports the missing entry

#### Scenario: Subagent depth
- **WHEN** `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` is below 2 or not set
- **THEN** `warn` with the command `solo-sdd install --hooks`

#### Scenario: The source and gh
- **WHEN** `_source` is missing or does not match the current `ROOT`, or there is no `gh`
- **THEN** `warn` for each; for `gh`, that it is needed for `ship` and `spec-dispatch`

#### Scenario: Settings that are not hook entries
- **WHEN** the hooks are connected and the owner removed `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`, which is not set in the environment either, the status line, one deny rule or the merge rule
- **THEN** the `hooks` line is `ok hooks: in place`, and when the depth variable was the one removed, the depth line is `warn`

#### Scenario: The process guard entry removed
- **WHEN** the hooks are connected and the owner removed the `process-guard.py` entry from `~/.claude/settings.json`
- **THEN** the `hooks` line is `fail`, as for any other missing hook entry, and the `process guard` line is `warn process guard: not connected`

### Requirement: Doctor hook errors
When `_hooks` is in the state, `solo-sdd doctor` SHALL print `ok model policy` or `fail model policy: <reason>` when the deployed `~/.claude/hooks/model-policy.json` is missing or cannot be parsed. It SHALL always print `warn hook errors: <n> in the last 7 days, last: <line>` when `~/.claude/hook-state/errors.log` has lines dated within the last 7 days, `warn hook errors: unreadable` if it cannot be read, else `ok hook errors: none`; a line without a leading ISO time is not counted.

#### Scenario: A broken policy
- **WHEN** hooks are connected and `~/.claude/hooks/model-policy.json` is truncated
- **THEN** `doctor` prints `fail model policy:` with the parse error and exits 1

#### Scenario: Recent errors
- **WHEN** `errors.log` has two lines of yesterday and one of a month ago
- **THEN** `doctor` prints `warn hook errors: 2 in the last 7 days, last:` with the later line of yesterday

#### Scenario: A clean log
- **WHEN** `errors.log` is missing or has only older lines
- **THEN** `doctor` prints `ok hook errors: none`

#### Scenario: An unreadable log
- **WHEN** `~/.claude/hook-state/errors.log` is a folder
- **THEN** `doctor` prints a line starting with `warn hook errors: unreadable`, and the `context` hook adds no `hook errors:` line and does not fail

### Requirement: Process guard connected
`solo-sdd install --hooks` SHALL connect `process-guard.py` as a PreToolUse hook on `Bash|Monitor` as `docs/hooks.md` names it, with deny rules for `pkill`, `killall`, `kill`, `osascript`, `launchctl`, `shutdown`, recording in `_hooks` only what it added and never duplicating an entry connected by hand. `uninstall` SHALL remove only the recorded entries. `doctor` SHALL print `ok process guard: connected` or `warn process guard: not connected`.

#### Scenario: Connected by hand
- **WHEN** `settings.json` already has the process-guard hook entry and `install --hooks` runs
- **THEN** there is one such entry, `_hooks` does not record it, `uninstall` keeps it

#### Scenario: A fresh home
- **WHEN** `install --hooks` runs on a home without settings and then `uninstall`
- **THEN** after install the hook and the six deny rules are there, after uninstall none of them

#### Scenario: A missing script
- **WHEN** a process guard entry connected by hand with the command `docs/hooks.md` names stays after `uninstall` removed `~/.claude/hooks/process-guard.py`
- **THEN** the entry's command exits 0 with no output, so a Bash call passes
