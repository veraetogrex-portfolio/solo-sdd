## 1. Implementation

- [x] 1.1 Requirements Archived status exit codes and Archived status archive evidence: a row per form and scenario in the status tests of `tests/test_work_hooks.py`, and a Hypothesis test `test_archived_status_exit_codes_property` whose generator joins zero and non-zero exits of every form, with and without an arrow; the refusing rows and the property fail on the current code, and the property fails when one form is taken out of the pattern; proven by `/usr/bin/python3 tests/test_work_hooks.py`
- [x] 1.2 The two checks in `global/work_hooks.py`; the archive name is `<YYYY-MM-DD>-<CHANGE>`, as `solo_sdd/process_cli.py:309` writes it; every existing assertion kept; proven by the same file
- [x] 1.3 The stand `tests/stands/handback-forms.py`, which lays the hook out into a temporary home with `sync.py push`, never the owner's, and removes its folders itself; proven by its last line

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-handback-status-forms` and archive the change with `solo-sdd archive fix-handback-status-forms --yes`
