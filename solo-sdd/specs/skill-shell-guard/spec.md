# skill-shell-guard Specification

## Purpose
The guard of the inline shell commands that skills and slash commands run in Claude Code before their text reaches the model, and the version-gated connection of that guard by `solo-sdd install --hooks`.

## Requirements

### Requirement: Skill shell commands guarded
On `PreSkillShellCommand`, `guard` SHALL run on `tool_input.command`, whatever the `tool_name`, with the event's `cwd`, the secret, override, model, merge and history checks it runs on a Bash command, and SHALL answer a refusal of one of them with `hookEventName: "PreSkillShellCommand"`, `permissionDecision: "deny"` and that check's reason. A command every check passes SHALL get no answer. A `PreToolUse` input SHALL be checked as before.

#### Scenario: A secret read in a skill
- **WHEN** a skill with the inline command `cat .env` or `printenv` is invoked by `/name` in a Claude Code 2.1.332+ session
- **THEN** the skill is aborted, the reason is the `.env` read or environment dump reason, and the `.env` value does not reach the session

#### Scenario: A forced push in a skill
- **WHEN** a skill with the inline command `git push --force origin HEAD` is invoked
- **THEN** the skill is aborted with the forced-push reason

#### Scenario: A merge in a skill
- **WHEN** a skill with the inline command `gh pr merge 5 --squash` is invoked in a repository with a `solo-sdd/` tree
- **THEN** the skill is aborted with the reason naming `sdd-pr.py merge`

#### Scenario: A PowerShell command
- **WHEN** the event's `tool_name` is `PowerShell` and its command is `cat .env`
- **THEN** the answer is the same `deny` with the `.env` read reason

#### Scenario: Only the five checks
- **WHEN** the event's command is `codex --worktree`, which the worktree check refuses for a Bash tool call
- **THEN** the hook prints nothing and exits 0, while the same command as a `PreToolUse` Bash input is refused with `hookEventName: "PreToolUse"`

#### Scenario: An ordinary command
- **WHEN** a skill with the inline command `git status --short` is invoked
- **THEN** the hook prints nothing and exits 0, and the skill loads with the command's output

### Requirement: Unreadable skill shell input refused
On `PreSkillShellCommand`, input whose `tool_input` is not an object, or whose `tool_input.command` or `cwd` is missing, null or not a string, SHALL be refused with `permissionDecision: "deny"` naming `errors.log`, and `errors.log` SHALL hold the error. Stdin that is not a JSON object SHALL be refused the same way, as for every `guard` input.

#### Scenario: Unreadable input
- **WHEN** the hook gets stdin that is not JSON, a JSON list, or a `PreSkillShellCommand` event whose `tool_input.command` is absent, null or a list, or whose `cwd` is absent or a number
- **THEN** `guard` answers `deny` naming `errors.log`, and `errors.log` holds the error

### Requirement: Skill shell hook by version
`install --hooks` SHALL connect `guard` to `PreSkillShellCommand`, with no `matcher` and the PreToolUse guard's timeout and `onFailure`, when `claude --version` of the `claude` on the PATH reports 2.1.332 or newer, compared number by number, and record it. On an older version it SHALL remove only an entry it recorded; when the version is unknown (no `claude`, a failed call, no `X.Y.Z`) it SHALL leave the event as it is. It SHALL print the `skill shell guard:` line its scenarios name.

#### Scenario: A new Claude Code
- **WHEN** `claude --version` prints `2.1.332 (Claude Code)` and `install --hooks` then `uninstall --hooks` run
- **THEN** after install `hooks.PreSkillShellCommand` holds the guard entry once, with no `matcher`, so every `tool_name` reaches it, `timeout: 10` and `onFailure: "block"`, and the output says `skill shell guard: on`; after uninstall the settings are byte for byte as before

#### Scenario: An old or missing Claude Code
- **WHEN** no `PreSkillShellCommand` entry runs `work_hooks.py`, and `claude --version` prints `2.1.331 (Claude Code)`, exits 1, times out or prints no version, or `claude` is not on the PATH
- **THEN** no `PreSkillShellCommand` key is written and the output says `skill shell guard: off, ` followed by `Claude Code 2.1.331`, `claude --version failed: exit 1`, `claude --version failed: timeout`, `claude --version failed: no version in the output` or `claude not found`

#### Scenario: An unknown version with the entry connected
- **WHEN** a `PreSkillShellCommand` entry runs `work_hooks.py`, recorded or the owner's, and on a new `install --hooks` the call `claude --version` exits 1, times out, prints no version, or `claude` is not on the PATH
- **THEN** the entry stays and the output says `skill shell guard: unchanged, ` followed by `claude --version failed: exit 1`, `claude --version failed: timeout`, `claude --version failed: no version in the output` or `claude not found`

#### Scenario: A downgrade
- **WHEN** the entry was connected and recorded on 2.1.332, the owner added an own `PreSkillShellCommand` entry, and `install --hooks` runs with `claude --version` printing `2.1.331`
- **THEN** the recorded entry is removed, also when its text differs from what this version writes, the owner's entry stays, a key left empty is removed, and the output says `skill shell guard: off, Claude Code 2.1.331`, followed by `; your own entry stays in ~/.claude/settings.json` while the owner's entry is there

#### Scenario: A recorded entry of an older text
- **WHEN** the entry install recorded differs in text from the one this version writes (a later release changed the command or its options), and `install --hooks` runs on 2.1.332
- **THEN** the recorded entry is replaced by the current one, recorded so that uninstall gives the settings before the first install, and the output says `skill shell guard: on`

#### Scenario: An entry the owner wrote
- **WHEN** the settings already hold a `PreSkillShellCommand` entry running `work_hooks.py guard`, and `install --hooks` then `uninstall --hooks` run on 2.1.332 or on 2.1.331
- **THEN** the entry is not duplicated, not removed, and stays after uninstall; the output says `skill shell guard: on` on 2.1.332 and `skill shell guard: off, Claude Code 2.1.331; your own entry stays in ~/.claude/settings.json` on 2.1.331

#### Scenario: Broken settings
- **WHEN** `~/.claude/settings.json` does not parse as JSON
- **THEN** install prints `fail settings: ...`, leaves the file unchanged and prints no `skill shell guard:` line

### Requirement: Skill shell guard doctor row
`doctor` SHALL print a `skill shell guard` row from the `claude --version` that install reads and whether `hooks.PreSkillShellCommand` holds an entry running `work_hooks.py` (connected): `ok` when the entry matches the version or the version is unknown with no entry, `warn` naming the fix otherwise. With no `_hooks` and no entry the row SHALL be `ok skill shell guard: off, hooks not connected`. The `hooks` row SHALL ignore the event.

#### Scenario: Doctor rows
- **WHEN** `doctor` runs on 2.1.332 connected, 2.1.332 not connected, 2.1.331 connected, 2.1.331 not connected, without `claude` connected, and without `claude` not connected
- **THEN** the `skill shell guard` row is `ok skill shell guard: on, Claude Code 2.1.332`; `warn` naming `solo-sdd install --hooks`; `warn` naming `solo-sdd install --hooks` and `~/.claude/settings.json`; `ok skill shell guard: off, Claude Code 2.1.331`; `warn skill shell guard: connected, Claude Code version unknown: claude not found`; `ok skill shell guard: off, claude not found`; and the `hooks` row is `ok` in all six
