## 1. Implementation

- [x] 1.1 Requirements A link through a missing folder is refused and A link to a new file or folder is written through: rows for the six scenarios in `tests/test_init.py`, `ignore --write` for the first; the found input as an `@example` of `test_project_files_stay_in_the_project_property`, whose docstring names both requirements and which also checks that a refused path inside the project is one the system cannot open for a write; targets that end in `/` in its `TARGETS`; the four refusal rows and the example fail on the current code, and a mutant that refuses every dangling link fails the property; proven by `/usr/bin/python3 tests/test_init.py`
- [x] 1.2 The refusal in `link_out` of `solo_sdd/settings.py`, the one point the writers of "Project files stay in the project" pass (`archive` has its own check and does not change); every existing assertion kept; proven by `/usr/bin/python3 tests/test_init.py` and `/usr/bin/python3 tests/test_settings.py`
- [x] 1.3 The stand `tests/stands/link-through-missing.py`, which removes its folders itself; proven by its last line

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-link-through-dangling-link` and archive the change with `solo-sdd archive fix-link-through-dangling-link --yes`
