# Proposal

## Why

A refused text reaches the terminal, the session context and the settings screen whole and as it is, or ends the command with a traceback.

Reproduced on main 9240856 (2026-12-26):

- `solo-sdd/config` with the line `bad<ESC>[31mline`: `read_settings` of `global/sdd_pr.py` and `global/work_hooks.py` raise a message with the raw ESC, which `sdd-pr.py` prints; the `solo-sdd` command shows it as `\x1b`.
- `integrations:` with a refused value of 3,200 characters gives an error of 3,327 characters, and the SessionStart context is cut at 30,000 characters from its end, so long refused names push out the project text.
- `solo-sdd config set dispatch.limit` with 5,000 digits on Python 3.11 and later: a traceback, `ValueError: Exceeds the limit (4300 digits)` (`check_value`, `int(v)`).
- `solo-sdd migrate-agents` on an `AGENTS.md` that is not UTF-8: a traceback, `UnicodeDecodeError`.
- The settings screen draws `overrides ...: <item of AGENTS.md>` without `shown()` (`solo_sdd/settings_ui.py`, `row` and `detail`): a NUL in the item makes `addstr` raise `ValueError` (read, not run).

The cause: `solo_sdd/settings.py:232` (`int(v)`), `:225`, `:229`, `:233`, `:258`, `:272` (the whole value in the message), `solo_sdd/settings_ui.py:644` and `:667`, `solo_sdd/cli.py:346` (`migrate-agents`): every message builds its own text from the refused value; only the printing of the `solo-sdd` command escapes it, and nothing limits its length.

## What Changes

- The message of a refused value or line holds at most 200 characters of it, with the characters a terminal acts on written as escapes, in the package and in the scripts of `global/` alike.
- The session context shows a name in `integrations` with no folder cut to the same length.
- A number longer than 9 digits, alone or in a list, is refused as a number before it is converted.
- `migrate-agents` names the file that is not UTF-8 and exits 1.
- The settings screen shows the items of `AGENTS.md` escaped.

## Capabilities

### New Capabilities

### Modified Capabilities
- `settings`: ADDED A refused value is shown short and escaped, A long name with no folder in the session context, A long number is refused; MODIFIED Escaped setting output.
- `settings-ui`: ADDED Items of AGENTS.md on the screen are escaped.

## Impact

- `solo_sdd/settings.py`
- `solo_sdd/integrations.py`
- `solo_sdd/settings_ui.py`
- `solo_sdd/cli.py`
- `solo_sdd/init.py`
- `solo_sdd/providers.py`
- `solo_sdd/review_rules.py`
- `global/sdd_pr.py`
- `global/work_hooks.py`
- `global/sdd_dispatch_plan.py`
- `global/sdd_worktree.py`
- `docs/settings.md`
- `tests/test_settings.py`
- `tests/test_settings_ui.py`
- `tests/stands/refused-text.py`

## Out of Scope

- The limit of 30,000 characters of the session context itself.
- The texts of commands other than about settings and `AGENTS.md` items.
- A long allowed name in `integrations` where only a person reads it: `integrations list`, `check`, the title of a `doctor` row, the settings screen.
- `sdd-eval.py` on an `AGENTS.md` that is not UTF-8.
- The messages about an integration's own description file.
- The rules of `config set integrations` (`fix-integration-list-checks`) and the writers of links (`fix-link-through-dangling-link`).

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "Yes, take it", about the batch of the P2 and P3 findings of the audit of 2026-12-25 and the findings of the runs of 2026-12-25 and 2026-12-26. The finding: P2 "broken config line printed raw", "NUL in AGENTS.md crashes the settings screen", "a long key pushes out the session context"; P3 "long number in config set on Python 3.11+"; the runs of 2026-12-25: `migrate-agents` on a file that is not UTF-8, a refused value echoed whole.
