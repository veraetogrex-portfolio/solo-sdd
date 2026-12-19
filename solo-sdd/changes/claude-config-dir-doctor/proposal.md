# Proposal

## Why

Claude Code reads its user files from `CLAUDE_CONFIG_DIR` when that variable is set; solo-sdd always lays its Claude Code files into `~/.claude`, and `solo-sdd doctor` reports them as working.

- The Claude Code settings documentation (https://code.claude.com/docs/en/settings, read 2026-12-19): with `CLAUDE_CONFIG_DIR` set, "Claude Code then stores your settings, session history, and plugins there instead" of `~/.claude`.
- Claude Code 2.1.348 (npm, 2026-12-15) made a breaking change: "when it's set, `~/.claude` instructions stop loading". Claude Code 2.1.352 (npm, 2026-12-17) warns at startup when the value starts with `~`: "it isn't expanded, so each project gets its own config folder".
- solo-sdd writes the hook entries into `~/.claude/settings.json` (`solo_sdd/hooks.py:62`), their commands run `$HOME/.claude/hooks/work_hooks.py` and `process-guard.py` (`solo_sdd/hooks.py:7`, `:17`), and the opt-in global rules go to `~/.claude/CLAUDE.md` (`targets.json:37`). `grep -rn CLAUDE_CONFIG_DIR solo_sdd global sync.py targets.json docs` finds nothing (main 561f808, 2026-12-19).
- `doctor` reads the same `~/.claude/settings.json` and prints `ok hooks: in place` (`solo_sdd/doctor.py:67`), so with the variable set it calls the guard working while Claude Code loads none of it: the secret, history and merge checks are off without a word. For Codex, `doctor` already follows `CODEX_HOME` (`solo_sdd/doctor.py:276`).

## What Changes

- `solo-sdd doctor` prints a `claude-config-dir` line: `ok` when `CLAUDE_CONFIG_DIR` is unset, empty or names `~/.claude` itself after resolving links; otherwise `warn`, or `fail` with exit code 1 when solo-sdd hooks are connected, naming the value and the files Claude Code does not load (`~/.claude/settings.json`, where solo-sdd connects its hooks, and, since Claude Code 2.1.348, `~/.claude/CLAUDE.md` with the global rules), with control characters of the value escaped. The line also shows on the Machine section of `solo-sdd settings`, which lists the `warn` and `fail` rows of `doctor`.
- A value starting with `~` is taken as written, as Claude Code takes it, and the line adds `~ is not expanded`.
- `docs/cli.md` names the line in the `doctor` row; `docs/hooks.md` says that the hooks load only from `~/.claude/settings.json` and what `doctor` prints when `CLAUDE_CONFIG_DIR` points elsewhere.

## Capabilities

### New Capabilities

### Modified Capabilities
- `cli`: ADDED requirements Doctor Claude config folder and Doctor Claude config folder detail.

## Impact

- `solo_sdd/doctor.py`
- `tests/test_cli.py`
- `docs/cli.md`
- `docs/hooks.md`

## Out of Scope

- Laying the files out into `CLAUDE_CONFIG_DIR` (install, hook command paths, uninstall, `sync.py push`): a change of its own if the owner runs Claude Code with the variable; this change only stops `doctor` from calling the setup working.
- Skills in `~/.claude/skills`: whether Claude Code reads user skills from `CLAUDE_CONFIG_DIR` is not documented on the page read; the line names only the two files the sources confirm.
- The `hooks`, `process guard` and `sandbox read` rows of `doctor`: they keep reading `~/.claude/settings.json`; the new line is the signal next to them.
- `CODEX_HOME` for install: `doctor` already follows it for the Codex rules size.
- The open change `skill-shell-guard` adds its own `doctor` row and also edits `solo_sdd/doctor.py`, `docs/hooks.md` and `tests/test_cli.py`; no requirement is shared, the dispatcher runs the two one after the other by Impact.

## Depends On

none

## Source

The owner, in the weekly competitor review task (translated from Russian): "Whatever is better than what we have now, add it to the changes, or what you consider better in terms of functionality." The finding: the Claude Code CHANGELOG entries 2.1.348 (2026-12-15) and 2.1.352 (2026-12-17) on `CLAUDE_CONFIG_DIR`, checked against `solo_sdd/hooks.py`, `solo_sdd/doctor.py` and `targets.json` on main 561f808, 2026-12-19.
