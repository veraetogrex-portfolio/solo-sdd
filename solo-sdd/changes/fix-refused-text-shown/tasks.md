## 1. Implementation

- [x] 1.1 Requirements A refused value is shown short and escaped, A long name with no folder in the session context, A long number is refused and Items of AGENTS.md on the screen are escaped: a row per scenario in `tests/test_settings.py` and `tests/test_settings_ui.py`, which fail on the current code (the number rows by the digit count, so they fail on every Python; the leading zeros row fails on Python 3.11 and later), and a property-based test (Hypothesis) named after the first over lines, keys and values with control characters, lengths 199, 200, 201 and more, and digit strings of 9, 10 and over 4,300 digits, leading zeros among them, which fails when the cut, the escape or the digit limit is dropped; proven by `/usr/bin/python3 tests/test_settings.py`
- [x] 1.2 One function for a refused text in the shared settings block (its source `solo_sdd/settings.py`, copied by the shared block command of `docs/development.md`), used by every message, and one number check for the kinds `int` and `ints`; the name with no folder of the integration reader block (its source `solo_sdd/integrations.py`); `migrate-agents` and the settings screen; every existing assertion kept; proven by the two test files and `/usr/bin/python3 tests/test_sync_blocks.py`
- [x] 1.3 The stand `tests/stands/refused-text.py`, which lays the scripts out into a temporary home with `sync.py push`, opens the real settings screen on a pseudo-terminal and removes its folders itself; proven by its last line

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-refused-text-shown` and archive the change with `solo-sdd archive fix-refused-text-shown --yes`
