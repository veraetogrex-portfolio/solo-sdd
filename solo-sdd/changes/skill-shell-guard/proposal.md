# Proposal

## Why

A skill or a slash command can hold inline shell commands (`!` and a backquoted command at the start of a line). Claude Code runs them before the skill text reaches the model, and the `guard` hook never sees them:

- `guard` is connected only as a PreToolUse hook on the tools `Bash|Read|Grep|Write|Edit|MultiEdit|NotebookEdit|Agent|EnterWorktree|SubagentHandback|AskUserQuestion` (`solo_sdd/hooks.py:48`), and `cmd_guard` checks shell text only in its `Bash` branch (`global/work_hooks.py:2952`).
- The Claude Code skills documentation (https://code.claude.com/docs/en/skills, read 2026-11-28) says these commands run before the skill content is sent to Claude and are checked against permission rules; the hooks documentation says the PreToolUse hook for `Skill` fires only when Claude calls the tool (that a typed `/name` therefore skips every PreToolUse check is our reading of it).
- So a third-party skill or command with an inline `cat .env`, `printenv` or `git push --force` runs past the secret guard and the history guard. Only the `Read(**/.env)` entry of `permissions.deny` (`solo_sdd/hooks.py:19`) still applies; it covers neither environment dumps nor forced pushes. solo-sdd's own skills hold no such command (`grep` over `skills/`, `global/` and `integrations/`, 2026-11-28); the bundled and third-party skills in the agent folders are outside that check.
- Claude Code 2.1.332 (npm, 2026-11-24) added the hook event `PreSkillShellCommand`, which can refuse the inline shell commands of a skill or a command as it loads; its CHANGELOG adds that on 2.1.331 and older a settings file naming the event opens a startup dialog.
- The hooks documentation does not describe the event yet (read 2026-11-28). Read from the 2.1.332 binary (`@anthropic-ai/claude-code-linux-x64@2.1.332`, not run): one hook call per command; the input holds the common fields (`session_id`, `cwd`, …) and `tool_name` (`Bash` or `PowerShell`, the matcher's subject), `tool_input.command`, `tool_use_id`, `command_name`, `command_source`, `invoked_by`; an answer `hookSpecificOutput` with `hookEventName` `PreToolUse` or `PreSkillShellCommand` and `permissionDecision: "deny"` becomes `decision: "block"` with its reason, as does a top-level `decision: "block"`; `updatedInput`, `ask` and prompt or agent hooks refuse the command.

## What Changes

- `guard` answers `PreSkillShellCommand`: the command text goes through the checks its `Bash` branch runs that read only the command and `cwd` (secrets, override, model, merge, history), and a refused command aborts the skill with the guard's reason. Unreadable input is refused, as the secret checks fail closed.
- `solo-sdd install --hooks` connects the event only when the `claude` on the PATH reports 2.1.332 or newer, with the timeout and `onFailure` of the PreToolUse guard entry, records it in `_hooks`, and prints a `skill shell guard:` line; on an older Claude Code it removes only an entry it recorded, and on a failed version call it leaves the event as it is.
- `solo-sdd doctor` prints a `skill shell guard` row: `ok` when connected on 2.1.332+, `warn` when 2.1.332+ and not connected, or connected and the version is older; the `hooks` row is not changed by the event.
- `docs/hooks.md` names the event, the version gate, that other Claude Code clients reading the same settings file may be older, and that skills run by Codex stay outside the guard.

## Capabilities

### New Capabilities
- `skill-shell-guard`: the guard of the inline shell commands of skills and commands in Claude Code and its version-gated connection.

### Modified Capabilities

## Impact

- `global/work_hooks.py`
- `solo_sdd/hooks.py`
- `solo_sdd/doctor.py`
- `docs/hooks.md`
- `tests/test_work_hooks.py`
- `tests/test_cli.py`

## Out of Scope

- Codex skills: Codex has no such event; the line in `docs/hooks.md` is the whole Codex part.
- `disableSkillShellExecution` in the settings: it turns off every inline command, including the owner's own skills; not set by install.
- `guard_worktree`, `guard_archive` and the claim notes of the `Bash` branch: they act on the session's own worktree and archive steps, not on what a skill runs while it loads.
- New checks on the command text: the event gets the checks a Bash command already gets; the known bypasses of `secret-guard` and `history-guard` stay as they are.
- The open changes `fix-env-word-backtrack` and `fix-guard-spaced-assignment`: they change the Bash checks themselves; this change only routes one more input into them.

## Depends On

none

## Source

The owner, in the weekly competitor review task (translated from Russian): "Whatever is better than what we have now, add it to the changes, or what you consider better in terms of functionality." The finding: the Claude Code 2.1.332 CHANGELOG (`PreSkillShellCommand`), checked against `solo_sdd/hooks.py` and `global/work_hooks.py` on main 069a8d5, 2026-11-28.
