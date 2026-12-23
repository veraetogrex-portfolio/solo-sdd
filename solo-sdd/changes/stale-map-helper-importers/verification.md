## Live Scenario

All commands from `tests/`: `python3 -m unittest test_runner.AffectedFiles.test_a_stale_map`.

1. Before the edit of `tests/test_runner.py`, remove `"tests/test_shared_duty_stand.py"` from the `tests/cpu_clock.py` key of `tests/affected.json` and run the command → `OK`: the gap; restore the map with `git checkout tests/affected.json`.
2. After the edit, on the map with `tests/test_providers.py` added under `tests/marks.py` → `OK`; with that line removed again → `FAILED`, naming `tests/marks.py` and `tests/test_providers.py`; restore it.
3. The same removal as step 1 → `FAILED`, the failure names `tests/cpu_clock.py` and `tests/test_shared_duty_stand.py`; restore the map.
4. Remove `"tests/test_skill_commands.py"` from the `tests/skill_text.py` key → `FAILED`, naming `tests/skill_text.py` and `tests/test_skill_commands.py`; restore the map.
4a. Delete the whole `tests/shared_repo.py` key → `FAILED`, naming `tests/shared_repo.py` and its importers, no `KeyError`; restore the map.
5. `python3 tests/run.py --jobs 5 --affected tests/cpu_clock.py` → the summary line `files: <n>, failed: 0`, and an `ok tests/test_shared_duty_stand.py` line.

## Needs

none

## Fallback

Not needed: every step runs locally.

## Result

<!-- Filled during apply: date, what was run, what was observed. -->

## Not Verified

<!-- Filled during apply: what stayed unproven and why. Write: nothing - if all proven. -->

## Decisions Without Owner

- analyze: the new check fails on the current map (`tests/test_providers.py` imports marks with a `# noqa` suffix the old regex missed) → map entry added and the marks equality reads the same reader — a real unmapped importer, so the map is fixed rather than the check narrowed.
- analyze: the transitive helper clause had nothing to exercise (no helper imports another) → dropped from the scenario, named in Out of Scope.
- analyze: "imports" was undefined → the runner's module-body reader is shared through `body_imports`, the form the requirement Test imports found before the run already names.
- analyze: test files imported by other tests (`tests/test_settings.py`, `tests/test_integration_run.py`) → counted as modules of `tests/` too — the request asks for every module test files import, and both are mapped today.
- analyze: a folder key holding a module of `tests/` → the check reads the file key only — no such key exists; named in Out of Scope.
- analyze: a helper with no key → counts as an empty key, so the failure names the helper and the files instead of a KeyError.
