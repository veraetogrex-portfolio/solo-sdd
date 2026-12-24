## Live Scenario

1. `/usr/bin/python3 tests/stands/update-and-doctor.py` runs the real `solo-sdd` command as a process in temporary HOME folders it creates and removes, one line per step, and ends with `PASS 5/5`:
   1. `state.json` holds `{broken`: `update` prints `fail state:` and the upgrade command as its last line, exit code 1.
   2. Under `/usr/bin/python3` with `tomllib` blocked, `project_doc_max_bytes = 65536`, `foo = [broken` and 33,000 bytes of project files: `fail rules-size:` with `config.toml unreadable`; without the broken line, `ok rules-size:`.
   3. After `install --hooks`, with the depth variable cleared from the environment: the depth variable, the status line, a deny rule and the merge rule removed one by one: `ok hooks: in place` each time, `warn depth:` for the first; the `process-guard.py` entry removed: `fail hooks:`.
   4. `errors.log` is a folder: `warn hook errors: unreadable`.
   5. The process guard entry connected by hand with the command `docs/hooks.md` names: after `uninstall` it stays, its command run by `sh` exits 0 with no output.
2. `python3 -m unittest test_cli` from `tests/` passes with `SOLO_SDD_TESTS=slow`, its new rows included.

## Needs

none

## Fallback

Not needed: the scenario needs nothing external.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: the kept findings of the plan-time run are in `analyze-plan.md`, not fixed at plan time → 17 changes were planned in one session; the orchestrator fixes every kept CRITICAL and HIGH at `spec-next` step 4a, before the first code edit, together with its own outside run.
- analyze: the status line, the process deny rules and the merge rule have no `doctor` row → left unreported: an owner may remove them on purpose, and `install --hooks` puts them back.
- analyze: the process guard entry in the `hooks` row → still counted there: it is a hook entry, and its absence is a `fail` today; excluding it would weaken the check.
- analyze: an entry connected with the old process guard command → not rewritten: an entry connected by hand is the owner's; `docs/hooks.md` names the replacement.
- analyze: the `context` hook on an unreadable log → silent as before, `doctor` names it.
- analyze: the process guard with an interpreter that does not run → out of scope, still refuses: the audit names only the missing script, and a guard that cannot start should not pass silently.
- analyze: the two LOW findings (no criterion for the doc sentences, cited lines off by one or two) → the doc sentences are read by the reviewer; the lines are close enough to find the place.
- analyze: "Unreadable config" and "Valid TOML without tomllib" met on invalid TOML whose brackets close → the reader refuses a bare value that is no literal and a repeated key; an error inside closed brackets and a repeated table are named in a scenario as not noticed, because a whole TOML parser for Python before 3.11 is not worth two keys.
- analyze: `doctor` reads the depth variable from the environment first → the scenario and the stand clear it.
- The reader without `tomllib` was compared with `tomllib` on 300,000 generated files (Python 3.12, one-off, not kept): the only differences seen are errors of the kinds the scenario names as not noticed.
