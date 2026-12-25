## 1. Implementation

- [ ] 1.1 Rows for every scenario in `tests/test_process_cli.py`, `tests/test_init.py`, `tests/test_cli.py`, `tests/test_integration_points.py` and `tests/test_settings_ui.py`, with a link loop, a broken link and a link to a folder, and a Hypothesis test named after "Project files stay in the project" over nested, relative, chained, broken and looped links and links into `.git` and `.GIT` that fails when the check of the real path is taken out; the refusal rows fail on the current code when each file runs as `python3 tests/<file>.py`
- [ ] 1.2 `write_file` in `solo_sdd/settings.py`, the one place every project write passes: it checks the real path by `link_out`, which a command also calls for all its files before the first write, and writes through a new temporary file; `init` and `new` pass the folders they create through `link_out`; `write_file` is called from `solo_sdd/process_cli.py`, `solo_sdd/init.py`, `solo_sdd/cli.py` and `solo_sdd/integration_run.py`; `archive` refuses every link and its rollback removes only the file it made; the five test files pass
- [ ] 1.3 The stand `tests/stands/writes-through-links.py`, which removes its folders itself, and the refusal in `docs/cli.md`; it prints every check passed

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-writes-through-links` and archive the change with `solo-sdd archive fix-writes-through-links --yes`
