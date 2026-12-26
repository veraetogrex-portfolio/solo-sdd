## 1. Implementation

- [ ] 1.1 Requirement A link through a missing folder is refused: rows for the four scenarios in `tests/test_init.py` and the found input as an `@example` of `test_project_files_stay_in_the_project_property`; the first two and the example fail on the current code; proven by `/usr/bin/python3 tests/test_init.py`
- [ ] 1.2 The refusal in `link_out` of `solo_sdd/settings.py`, the one point all writers pass; every existing assertion kept; proven by `/usr/bin/python3 tests/test_init.py` and `/usr/bin/python3 tests/test_settings.py`
- [ ] 1.3 The stand `tests/stands/link-through-missing.py`, which removes its folders itself; proven by its last line

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-link-through-dangling-link` and archive the change with `solo-sdd archive fix-link-through-dangling-link --yes`
