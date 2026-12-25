## 1. Implementation

- [x] 1.1 Rows in `tests/test_import_openspec.py` for every scenario, hostile input with them (a link loop, a link to a folder outside, a control character in a link target, a 1 MB one-line context, a NUL in the value: refused raw); they fail on the current code: `python3 tests/test_import_openspec.py`. Two Hypothesis tests (no process per example): one named after Import project files writes a drawn text (quotes, `#`, `: `, leading indicators, spaces, blank lines, CRLF, a byte order mark) in each YAML form that can hold it, folding the breaks by the form's rule, and reads the same text back, failing when one form is removed; one named after Links in the imported tree refused draws the place of a link (every level, file or folder, both trees) and its target (inside, outside, missing, a loop) and expects the refusal, failing when the check is dropped from one read. Fixed rows take their values from the YAML 1.2 specification
- [x] 1.2 In `solo_sdd/import_openspec.py` every read of the import passes the one check `link_refusal` of `solo_sdd/settings.py`, which gets an optional path (its callers for `solo-sdd/config` unchanged), and a reader of the text forms of `context`; `python3 tests/test_import_openspec.py` passes
- [x] 1.3 Both steps in `tests/stands/openspec-import.py`, which builds its tree from `examples/demo` and no longer from the git history a published clone does not have, in `docs/cli.md` and `docs/migrate.md` the sentence that any link in what is read of `openspec/` or in `solo-sdd/` and a `context` the import cannot read are refused with nothing written; the stand prints every check passed

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-import-links-and-context` and archive the change with `solo-sdd archive fix-import-links-and-context --yes`
