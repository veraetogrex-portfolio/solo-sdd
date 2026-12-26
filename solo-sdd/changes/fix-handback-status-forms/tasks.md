## 1. Implementation

- [ ] 1.1 Requirements Archived status exit codes and Archive of the named change: a row per form and scenario in the status test of `tests/test_work_hooks.py`; the refusing rows fail on the current code; proven by `/usr/bin/python3 tests/test_work_hooks.py`
- [ ] 1.2 The two checks in `global/work_hooks.py`; the archive name is `<YYYY-MM-DD>-<CHANGE>`, as `solo_sdd/process_cli.py:309` writes it; every existing assertion kept; proven by the same file
- [ ] 1.3 The stand `tests/stands/handback-forms.py`, which removes its folders itself; proven by its last line

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-handback-status-forms` and archive the change with `solo-sdd archive fix-handback-status-forms --yes`
