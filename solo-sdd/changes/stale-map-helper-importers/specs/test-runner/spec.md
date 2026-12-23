## MODIFIED Requirements

### Requirement: Affected files
`python3 tests/run.py --affected <path>...` SHALL run the test files `tests/affected.json` maps to the given paths (a key is a file, or a folder ending in `/` that holds the path; a folder path also takes the keys inside it), the files the map marks as always run, and every test file the map names nowhere; a path no key holds SHALL run the whole suite.

#### Scenario: An edit of the plan script
- **WHEN** the runner gets `--affected global/sdd_dispatch_plan.py`
- **THEN** it runs `tests/test_sdd_dispatch_plan.py`, `tests/test_sdd_eval.py` and the other files the map gives for that path, the always-run files and the files the map names nowhere, and not `tests/test_sdd_pr.py`, `tests/test_sdd_worktree.py` or `tests/test_work_hooks.py`

#### Scenario: An unknown path
- **WHEN** the runner gets `--affected tools/new.py`, which no key of the map holds
- **THEN** it runs the whole suite

#### Scenario: A stale map
- **WHEN** a key of `tests/affected.json` is no existing path, or a value is no existing test file
- **THEN** `tests/test_runner.py` fails naming the key or the value

#### Scenario: A helper importer missing from the map
- **WHEN** a `tests/test_*.py` file imports another module of `tests/` (a `tests/<name>.py`, a helper or another test file) by an `import` or `from … import` statement in its module body, in any form (`import marks  # noqa`, `import a, marks`, `from cpu_clock import cpu`), and the module's file key in `tests/affected.json` does not name that file or is missing
- **THEN** `tests/test_runner.py` fails naming the module and the file, for every module of `tests/` the test files import and not only `tests/marks.py`
