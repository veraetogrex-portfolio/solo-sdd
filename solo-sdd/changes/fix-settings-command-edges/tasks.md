## 1. Implementation

- [ ] 1.1 Rows in `tests/test_settings.py` for Requirements Config command, Ignore command and Settings file, one per reproduction item. They fail on the current code: `python3 tests/test_settings.py`
- [ ] 1.2 Catch the parse of the new text in `config set` and escape printed values in `solo_sdd/settings.py`; find the tree in `ignore` of `solo_sdd/cli.py` like `config`; `python3 tests/test_settings.py` passes for these rows
- [ ] 1.3 Refuse a symlink and write atomically (a temporary file and `os.replace`) in the settings writers of `solo_sdd/settings.py`, `solo_sdd/settings_ui.py` and `solo_sdd/init.py`; `python3 tests/test_settings.py` and `python3 tests/test_settings_ui.py` pass

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-settings-command-edges` and archive the change with `solo-sdd archive fix-settings-command-edges --yes`
