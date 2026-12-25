## 1. Implementation

- [ ] 1.1 Rows in `tests/test_import_openspec.py` for every scenario, hostile input with them (a link loop, a link to a folder outside, a 1 MB one-line context, a NUL in the value); they fail on the current code: `python3 tests/test_import_openspec.py`. A Hypothesis test named after Import project files (no process per example) writes a drawn text in each YAML form and reads the same text back; it fails when one form is removed
- [ ] 1.2 In `solo_sdd/import_openspec.py` one check every read of the import passes, and a reader of the text forms of `context`; `python3 tests/test_import_openspec.py` passes
- [ ] 1.3 Both steps in `tests/stands/openspec-import.py`, the refusal in `docs/cli.md`; the stand prints every check passed

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-import-links-and-context` and archive the change with `solo-sdd archive fix-import-links-and-context --yes`
