## Live Scenario

1. In a temporary project with an enabled `mc` that has rules: a broken line in its description, then `solo-sdd init --yes` exits 1 naming the file and `AGENTS.md` keeps the section.
2. `git mv r.py r.txt` and `solo-sdd check --point checks --changed` runs the check of `applies: *.py`.
3. After `solo-sdd install` into a temporary home, the laid-out `context` hook by its entry point (`~/.claude/hooks/work_hooks.py context`, JSON on stdin) in a project with `integrations: antislop` prints no `integration errors`. The stands `/usr/bin/python3 tests/stands/integration-rules.py`, `/usr/bin/python3 tests/stands/integration-run.py` and `/usr/bin/python3 tests/stands/integration-doctor.py` hold one step each and print every check passed.

## Needs

none

## Fallback

none

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: `integrations disable other` with an enabled broken `mc` contradicted "Integrations command" → refused with exit 1, config and block unchanged, "Integrations command" is MODIFIED — the settings line and the block change together, as for a refused `rules.md`; dropping the config line alone was rejected.
- analyze: `disable` of a stale name while another enabled one is broken → refused too, one rule for every call that rewrites the block.
- analyze: two broken enabled integrations → `disable` of one is refused naming the other's file, as "Rules text refused" does; the way out is to repair the named file. Disabling one while the block keeps a stale section was rejected.
- analyze: where the hook, laid out alone, finds the bundled set → `<_source>/integrations` by `state.json`, which `install` writes and `doctor` already compares; a typed list and a new state key were rejected. When it is not found the line stays and names `solo-sdd install`.
- analyze: the four test files, the review scenario, the old path on stdin, a key without a line, "write no file", the names of neighbouring changes, the wording of the bound → fixed in the artifacts.
- analyze: an enabled name whose folder is gone → Out of Scope, with the reason.
- analyze: the `stop` hook counts only files the session edited → its scenario says so; a rename by the shell alone is seen when Claude Code reports the old path in `bashEditDiff`, not checked here.
- Two stands were red on the base (steps older than the bundled integrations and the step files of `spec-next`): `integration-doctor` now switches the bundled ones off for its rows and `integration-rules` reads step 7a from `acceptance.md`; no check was dropped.
- review, round 1: a source under a closed folder, or listable but not searchable, read as absent → `find_integrations` takes only a missing path as absent, one fix for every caller.
- review, pre-existing: a refused value is echoed whole into the error (60,000 characters fill the session context) → not fixed, the length of an error is in Out of Scope.
