## 1. Implementation

- [ ] 1.1 Rows in `tests/test_skill_commands.py`: §12 of `global/AGENTS.md` names a `Dial` line with three numbers from 1 to 3; the §1 actions-first rule, the `No action follows:` line and the §6 step-request definition; the analysis exemption and the no-file case as sentences of their own. The §12 and sentence rows fail on the current text: `python3 tests/test_skill_commands.py`
- [ ] 1.2 Edit §1 and §12 of `global/AGENTS.md` (every line at most 600 characters, the action-first stand's selftest still passes: `python3 tests/stands/action-first.py selftest`); `python3 tests/test_skill_commands.py` passes

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-global-rules-text` and archive the change with `solo-sdd archive fix-global-rules-text --yes`
