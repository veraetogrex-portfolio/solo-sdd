## Purpose

The guard of the inline shell commands that skills and slash commands run in Claude Code before their text reaches the model, and the version-gated connection of that guard by `solo-sdd install --hooks`.

## ADDED Requirements

### Requirement: Skill shell commands guarded
On `PreSkillShellCommand`, `guard` SHALL run on `tool_input.command`, with the event's `cwd`, the secret, override, model, merge and history checks it runs on a Bash command, and SHALL answer a refusal of one of them with `permissionDecision: "deny"` and that check's reason. Input that is not a JSON object, or whose command or `cwd` is missing or not a string, SHALL be refused naming `errors.log`. A command every check passes SHALL get no answer.

#### Scenario: A secret read in a skill
- **WHEN** a skill with the inline command `cat .env` or `printenv` is invoked by `/name` in a Claude Code 2.1.332+ session
- **THEN** the skill is aborted, the reason is the `.env` read or environment dump reason, and no secret value reaches the session

#### Scenario: A forced push in a skill
- **WHEN** a skill with the inline command `git push --force origin HEAD` is invoked
- **THEN** the skill is aborted with the forced-push reason

#### Scenario: A merge in a skill
- **WHEN** a skill with the inline command `gh pr merge 5 --squash` is invoked in a repository with a `solo-sdd/` tree
- **THEN** the skill is aborted with the reason naming `sdd-pr.py merge`

#### Scenario: An ordinary command
- **WHEN** a skill with the inline command `git status --short` is invoked
- **THEN** the hook prints nothing and exits 0, and the skill loads with the command's output

#### Scenario: Unreadable input
- **WHEN** the hook gets stdin that is not JSON, a JSON list, or an event whose `tool_input.command` is absent or a list, or whose `cwd` is a number
- **THEN** `guard` answers `deny` naming `errors.log`, and `errors.log` holds the error

### Requirement: Skill shell hook by version
`install --hooks` SHALL connect `guard` to `PreSkillShellCommand`, with the PreToolUse guard's timeout and `onFailure`, only when the `claude` on the PATH reports 2.1.332+, record it in `_hooks` and print `skill shell guard: on` or `off, <reason>`. On an older version it SHALL remove only a recorded entry; on a failed call it SHALL leave the event as it is. `doctor` SHALL print a `skill shell guard` row; the `hooks` row SHALL ignore the event.

#### Scenario: A new Claude Code
- **WHEN** `claude --version` prints `2.1.332 (Claude Code)` and `install --hooks` then `uninstall --hooks` run
- **THEN** after install `hooks.PreSkillShellCommand` holds the guard entry once, with `timeout: 10` and `onFailure: "block"`, and the output says `skill shell guard: on`; after uninstall the settings are byte for byte as before

#### Scenario: An old or missing Claude Code
- **WHEN** `claude --version` prints `2.1.331 (Claude Code)` or `claude` is not on the PATH, and no entry was recorded
- **THEN** no `PreSkillShellCommand` key is written and the output says `skill shell guard: off, Claude Code 2.1.331` or `off, claude not found`

#### Scenario: A failed version call
- **WHEN** the guard entry was connected and recorded, and on a new `install --hooks` the call `claude --version` exits 1 or times out
- **THEN** the entry stays and the output says `skill shell guard: unchanged, claude --version failed: <exit code or timeout>`

#### Scenario: A downgrade
- **WHEN** the entry was connected and recorded on 2.1.332, and `install --hooks` runs with `claude --version` printing `2.1.331`
- **THEN** the recorded entry is removed, an owner's own `PreSkillShellCommand` entry stays, and the output says `skill shell guard: off, Claude Code 2.1.331`

#### Scenario: Doctor rows
- **WHEN** `doctor` runs on 2.1.332 with the entry connected, on 2.1.332 without it, and on 2.1.331 with it connected
- **THEN** the `skill shell guard` row is `ok`, then `warn` naming `solo-sdd install --hooks`, then `warn` naming `solo-sdd uninstall --hooks`, and the `hooks` row is `ok` in all three

#### Scenario: An entry the owner wrote
- **WHEN** the settings already hold a `PreSkillShellCommand` entry running `work_hooks.py guard` and `install --hooks` then `uninstall --hooks` run on 2.1.332
- **THEN** the entry is not duplicated and stays after uninstall
