# Proposal

## Why

Three kinds of a broken `solo-sdd/config` get past the check that should name them. Reproduced on main 866ff28 (2026-12-26):

- `delivery.base: ma<NUL>in` is accepted (`config get` exits 0), and `solo-sdd review-rules` ends in a traceback `ValueError: embedded null byte`; `checklist.x.file: a<NUL>b.md` does the same to the checklist gate of `sdd-pr.py merge`. With `git.ignore: build<ESC>[31mx`, `solo-sdd ignore` prints the raw ESC to the terminal.
- `git.ignore: ` followed by 16 or more asterisks and an `x` keeps `config get` busy past 15 s (12 asterisks: about 2 s).
- A config that is not UTF-8 gives `'utf-8' codec can't decode byte 0xff in position 15` from `config list`, `config get` and `ignore`, without the name of the file.

The causes: `bad_name` and `bad_path` (`solo_sdd/settings.py:209-217`) refuse a list of characters whose only control one is the tab, though the `text` kind of `check_value` already asks `isprintable()`; `ignore_part_re` (`solo_sdd/settings.py:161`) writes one `[^/]*` per asterisk, which backtracks; `read_settings_text` (`solo_sdd/settings.py:330`) lets `UnicodeDecodeError` through.

## What Changes

- A branch name or path value with a character that cannot be printed is refused with the line of the config, as a wrong value is.
- A run of asterisks in a `git.ignore` item counts as one within a name, repeated `**/` parts as one, and `*?` pairs do not backtrack, so the check of the item ends at once.
- A config that is not UTF-8 is refused as `solo-sdd/config: not UTF-8` by every reader; `init` refuses it before its first write, the settings screen names it at a save.
- The scenario of "Escaped setting output" moves to a value that may still hold ESC.
- `init` given two values of a branch name names both short; a first value with ESC is refused by itself.
- The settings block is edited in `solo_sdd/settings.py` and copied into its four copies in `global/`.

## Capabilities

### New Capabilities

### Modified Capabilities
- `settings`: MODIFIED Escaped setting output (its scenario moves to a value that may still hold ESC); MODIFIED A refused value is shown short and escaped (a scenario of two values at init, whose first one may no longer hold ESC); ADDED Unprintable characters in names and paths; ADDED Long runs of asterisks in the ignore list; ADDED A settings file that is not UTF-8

## Impact

- `solo_sdd/settings.py`
- `global/work_hooks.py`
- `global/sdd_pr.py`
- `global/sdd_dispatch_plan.py`
- `global/sdd_worktree.py`
- `solo_sdd/init.py`
- `solo_sdd/settings_ui.py`
- `solo_sdd/review_rules.py`
- `tests/test_settings.py`
- `tests/test_settings_ui.py`
- `tests/stands/config-broken-values.py`
- `tests/stands/refused-text.py`
- `tests/stands/settings-tui.py`
- `tests/stands/settings-edges.py`

## Out of Scope

- Item texts of `AGENTS.md` read as written (`Prepare:`, `After refresh:`, `PR title:`, `Deploy:`, `Owner only:`).
- `global/work_hooks.py` outside the settings block: `fix-handback-exit-words`.
- What `init` does with a line of the config it cannot parse: it creates the missing tree files and names the line, as before.
- The blocked paths of `solo_sdd/init.py`: `fix-init-new-blocked-paths`.
- The owner gate of `global/sdd_pr.py`: `fix-owner-gate-agents-link`.

## Depends On

none

## Source

The owner, 2026-12-26 (translated from Russian): "First the leftovers", choosing the list of leftovers of the report of 2026-12-26 over the release of 0.4.2. The item: errors on broken input: a NUL in `delivery.base` or a checklist file, a long run of `*` in `git.ignore`, a non-UTF-8 `solo-sdd/config`, a raw control character printed by `solo-sdd ignore`.
