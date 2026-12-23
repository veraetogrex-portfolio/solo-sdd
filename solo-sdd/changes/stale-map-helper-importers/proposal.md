# Proposal

## Why

`test_a_stale_map` of `tests/test_runner.py` compares the test files that import a helper with its key in `tests/affected.json` only for `tests/marks.py`. A test file that imports `tests/cpu_clock.py`, `tests/shared_repo.py` or `tests/skill_text.py` without a map entry goes unnoticed, and `python3 tests/run.py --affected tests/cpu_clock.py` then skips it. Change cpu-bounds-remaining-tests (PR #135, merged 2026-12-23) had to add `tests/test_shared_duty_stand.py` under `tests/cpu_clock.py` by hand, and its reviewer flagged the gap.

## What Changes

- The module-body import reader of `tests/run.py` (now inside `missing_imports`) becomes a function of its own, `body_imports`, which `missing_imports` keeps calling, so the runner's import check and the stale-map check read imports by one definition.
- The stale-map check takes every `tests/test_*.py` file's imports from `body_imports`, takes every imported name that is a `tests/<name>.py` file (a helper such as `tests/cpu_clock.py`, or a test file another test imports, such as `tests/test_settings.py`), and fails naming each module with the importing files its file key does not name (a missing key names none).
- The `tests/marks.py` equality assertion stays and reads its importers from the same reader instead of the regex `^import marks$`, which missed `import marks  # noqa: E402`.
- `tests/affected.json` gets `tests/test_providers.py` under `tests/marks.py`: the only importer the new check finds unmapped on the current tree.

## Capabilities

### New Capabilities

### Modified Capabilities
- `test-runner`: the requirement Affected files gets the scenario A helper importer missing from the map.

## Impact

- `tests/test_runner.py`
- `tests/run.py`
- `tests/affected.json`

## Out of Scope

- Files that read a helper without importing it (a copy, a script they start): they stay mapped by hand.
- Imports of one helper by another: none exists today; a helper chain gets its check when one appears.
- A folder key that holds a module of `tests/`: none exists today; the check reads the module's file key only.
- Imports inside functions or through `importlib`: the runner's own import check reads only the module body too.

## Depends On

none

## Source

"`test_a_stale_map` of `tests/test_runner.py` (around lines 282-291) compares test-file imports with `tests/affected.json` only for `tests/marks.py`, so a test file that imports `tests/cpu_clock.py` without a map entry goes unnoticed and `tests/run.py --affected tests/cpu_clock.py` misses it. Make the stale-map check cover every helper module under `tests/` that test files import (at least `cpu_clock.py`; read the list from the imports, not a hard-coded one)" (task from the session that started this one, 2026-12-23)
