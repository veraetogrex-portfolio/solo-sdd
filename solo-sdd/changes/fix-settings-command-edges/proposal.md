# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: (1) `solo-sdd config set delivery.base $'main\x0bx'` crashes with a traceback; (2) `solo-sdd ignore` in a project whose `solo-sdd/` tree sits in a subfolder reads the defaults; (3) a dangling symlink at `solo-sdd/config` gets its outside target created by `config set`; (4) `config list` and `config get` print control characters of a value raw.

Cause: (1) `solo_sdd/settings.py:664` calls `parse_settings(new)` outside a try, while the settings screen catches it (`settings_ui.py:286`); (2) `solo_sdd/cli.py:145` reads the git-top settings, `config` uses `find_tree` (`settings.py:617`); (3) `solo_sdd/settings.py:671`, `settings_ui.py:604` and `init.py:290` write through a symlink, not atomically; (4) `solo_sdd/settings.py:635`, `:653` print values as they are, while the screen escapes them (`settings_ui.py:55`).

## What Changes

- `config set` refuses a value the file cannot hold with exit 1 and the reason.
- `solo-sdd ignore` finds the settings like `config`.
- Settings writes refuse a symlink and replace the file atomically.
- `config list` and `get` print a control character escaped.

## Capabilities

### New Capabilities

### Modified Capabilities
- `settings`: Config command, Ignore command, Settings file

## Impact

`solo_sdd/settings.py`, `solo_sdd/cli.py`, `solo_sdd/settings_ui.py`, `solo_sdd/init.py`, `tests/test_settings.py`, `tests/test_settings_ui.py`

## Out of Scope

- Readers of the hooks: `fix-hook-settings-copy`.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
