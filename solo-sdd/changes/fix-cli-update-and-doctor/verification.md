## Live Scenario

1. `/usr/bin/python3 tests/stands/update-and-doctor.py` runs the real `solo-sdd` command as a process in temporary HOME folders it creates and removes, one line per step, and ends with `PASS 5/5`:
   1. `state.json` holds `{broken`: `update` prints `fail state:` and the upgrade command as its last line, exit code 1.
   2. Under `/usr/bin/python3` with `tomllib` blocked, `project_doc_max_bytes = 65536`, `foo = [broken` and 33,000 bytes of project files: `fail rules-size:` with `config.toml unreadable`; without the broken line, `ok rules-size:`.
   3. After `install --hooks`, the depth variable, the status line and a deny rule removed one by one: `ok hooks: in place` each time, `warn depth:` for the first; the `process-guard.py` entry removed: `fail hooks:`.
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
