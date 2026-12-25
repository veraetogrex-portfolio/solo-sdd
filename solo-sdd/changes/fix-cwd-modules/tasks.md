## 1. Implementation

- [ ] 1.1 Rows for the scenarios in `tests/test_npm_package.py` and `tests/test_update_check.py`; they fail on the current code: `python3 tests/test_npm_package.py`. One row plants a file for every top-level name of `sys.stdlib_module_names` (Python 3.10+) and finds no mark
- [ ] 1.2 In `bin/solo-sdd.js` and `BOOT` of `solo_sdd/update_check.py` the current folder leaves the module path before the first import that is not built in; both test files pass

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-cwd-modules` and archive the change with `solo-sdd archive fix-cwd-modules --yes`
