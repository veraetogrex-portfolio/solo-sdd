## 1. Implementation

- [ ] 1.1 Rows for every scenario in `tests/test_init.py` and `tests/test_settings.py`; they fail on the current code: `python3 tests/test_init.py` and `python3 tests/test_settings.py`
- [ ] 1.2 One function that holds the project refusals of a value, asked by `config set`, the settings screen and every way of `init` before it writes; the two test files pass
- [ ] 1.3 The migration line in `solo-sdd config`, on stderr, once per run; a skill that reads stdout alone gets the same value as before; `docs/cli.md` names it; the two test files pass

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-init-refusals-and-old-keywords` and archive the change with `solo-sdd archive fix-init-refusals-and-old-keywords --yes`
