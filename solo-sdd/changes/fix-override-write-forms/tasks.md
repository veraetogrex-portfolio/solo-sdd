## 1. Implementation

- [ ] 1.1 Rows for the scenarios in `tests/test_work_hooks.py`, with an unclosed quote and a 200,000-character script inside the bound of the scenario Broken input around tee; the refused rows fail on the current code: `python3 -m unittest test_work_hooks` from `tests/`
- [ ] 1.2 In `global/work_hooks.py` the words of `sed` and the redirections through the readers `tee` uses, the old forms kept; the test file passes
- [ ] 1.3 The stand `tests/stands/override-write-forms.py` and the list in `docs/hooks.md`; it prints every check passed

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-override-write-forms` and archive the change with `solo-sdd archive fix-override-write-forms --yes`
