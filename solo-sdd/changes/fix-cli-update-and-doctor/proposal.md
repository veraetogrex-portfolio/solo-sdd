# Proposal

## Why

Reproduction, 2026-12-24, audit `docs/audit-2026-12-24.md`: (1) with a broken `state.json`, `solo-sdd update` prints only `fail state: ...` and exits 1 without the upgrade line; (2) on Python 3.9, `config.toml` with `project_doc_max_bytes = 65536` and `foo = [broken` gives `ok rules-size: 33000 of 65536` instead of the default limit and `config.toml unreadable`; (3) with hooks connected, removing the depth variable, the status line or a deny rule makes `doctor` print `fail hooks: entries not in place`; (4) an unreadable `errors.log` gives `ok hook errors: none`; (5) a process guard connected by hand blocks every Bash call after `uninstall` deleted its script.

Cause: (1) `solo_sdd/cli.py:297-298` prints the hint after `layout.push`, which raises into `main` at `:337-342`; (2) `solo_sdd/doctor.py:262-266` falls back to a regex reader that ignores TOML errors outside the two keys; (3) `solo_sdd/doctor.py:62` takes any step of `hooks.apply` as a missing hook entry; (4) `recent_errors` in `solo_sdd/doctor.py:138` reads any `OSError` as no lines; (5) the `GUARD` command of `solo_sdd/hooks.py:17` and `docs/hooks.md:90` has no missing-script prelude, unlike `G` at `:7`.

## What Changes

- `update` prints the upgrade line, after the failure line, also when the deployment raises.
- The fallback TOML reader of `doctor` reports a line it cannot classify as `config.toml unreadable` and reads valid multi-line values and tables as `tomllib` does.
- The `hooks` row compares only the hook entries, the process guard's included; a removed depth variable is named by the `depth` row alone, a removed status line, process deny rule or merge rule by no row.
- An unreadable errors log gives `warn hook errors: unreadable`; only a missing file or one without recent lines gives `none`. The `context` hook, which shares the reader, stays silent on it.
- The process guard command and its documented form exit 0 when the script is missing.

## Capabilities

### New Capabilities

### Modified Capabilities
- `cli`: Status and update, Doctor rules size, Doctor setup checks, Doctor hook errors, Process guard connected

## Impact

`solo_sdd/cli.py`, `solo_sdd/doctor.py`, `solo_sdd/hooks.py`, `global/work_hooks.py`, `docs/hooks.md`, `docs/cli.md`, `tests/test_cli.py`, `tests/stands/update-and-doctor.py`

## Out of Scope

- The `PowerShell` tool and Codex hook entries: not in the audit's findings.

- The `guard` entry's matcher and the entries of `hooks._need`: the change `fix-guard-bypass-forms`.
- The settings folder of the hooks' readers: the change `fix-hook-settings-copy`.
- A `/usr/bin/python3` that does not run: the process guard entry then still refuses every Bash call, as today.
- A process guard entry already connected with the old command: neither `install` nor `doctor` rewrites or names it; `docs/hooks.md` says how to replace it.

## Depends On

none

## Source

"Decide everything; you may raise the number of parallel changes in work to 4" (2026-12-24, translated from Russian), answering the audit report of `docs/audit-2026-12-24.md` (P1 7, P2 22, P3 18), after "Fix the P1 first" (2026-12-24, translated from Russian)
