## 1. Implementation

- [ ] 1.1 Rows for the scenarios "Standard module names in the current folder" and "PYTHONPATH names the current folder" and "An old Python that answers on stderr" in `tests/test_npm_package.py` and "A project with its own json.py" and "PYTHONPATH names the project" in `tests/test_update_check.py`; they fail on the current code: `python3 tests/test_npm_package.py`, `python3 tests/test_update_check.py`. In both files a row plants a file for every top-level name of `sys.stdlib_module_names` (Python 3.10+) and finds no mark
- [ ] 1.2 `bin/solo-sdd.js` and `program()` of `solo_sdd/update_check.py` start Python isolated (`-I`), so neither the current folder nor `PYTHONPATH` is on its module path; the wrapper asks the version with `-V`, which runs no code, and reads the first `major.minor` of its stdout or stderr; `update()` runs `python -m pip` from the root folder `/`, and `run()` starts every update step without `PYTHONPATH`. Both test files pass; only the fake Pythons of `tests/test_npm_package.py` follow the new arguments, every assertion stays
- [ ] 1.3 The stand `tests/stands/cwd-modules.py` with the three rows of the Live Scenario; it prints `SUMMARY: all rows passed`

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-cwd-modules` and archive the change with `solo-sdd archive fix-cwd-modules --yes`
