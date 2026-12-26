## 1. Implementation

- [ ] 1.1 Requirements A refused value is shown short and escaped and Items of AGENTS.md on the screen are escaped: a row per scenario in `tests/test_settings.py` and `tests/test_settings_ui.py`, which fail on the current code (the number row by the digit count, so it fails on every Python), and a property-based test (Hypothesis) of the first over keys and values with control characters and lengths around 200, which fails when the cut or the escape is dropped; proven by `/usr/bin/python3 tests/test_settings.py`
- [ ] 1.2 One function for a refused text in the shared settings block (its source `solo_sdd/settings.py`, copied by the shared block command of `docs/development.md`), used by every message; the number check, `migrate-agents` and the settings screen; every existing assertion kept; proven by the two test files and `/usr/bin/python3 tests/test_sync_blocks.py`
- [ ] 1.3 The stand `tests/stands/refused-text.py`, which removes its folders itself; proven by its last line

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-refused-text-shown` and archive the change with `solo-sdd archive fix-refused-text-shown --yes`
