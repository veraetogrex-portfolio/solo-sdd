## Live Scenario

1. In a temporary project with an enabled `mc` that has rules: a broken line in its description, then `solo-sdd init --yes` exits 1 naming the file and `AGENTS.md` keeps the section.
2. `git mv r.py r.txt` and `solo-sdd check --point checks --changed` runs the check of `applies: *.py`.
3. The `context` hook by its entry point (`work_hooks.py context`, JSON on stdin) in a project with `integrations: antislop` prints no `integration errors`. The stands `tests/stands/integration-rules.py`, `tests/stands/integration-run.py` and `tests/stands/integration-doctor.py` hold one step each and print every check passed.

## Needs

none

## Fallback

none

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

<!-- Filled during apply: choices made without asking, and new changes created for out-of-scope work. -->
