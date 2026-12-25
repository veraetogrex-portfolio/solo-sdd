## 1. Implementation

- [x] 1.1 Rows in `tests/test_work_hooks.py` for the scenarios Sed scripts with shell signs, Redirections into odd paths and Sed that writes no carrier file, with an unclosed quote and a 200,000-character `sed` script inside the bound of the scenario Broken input around tee; the `sed` rows with shell signs and the redirections into a quoted path with a space, `>& ~/.zshrc`, `>! ~/.zshrc` and `>>! ~/.zshrc` fail on the current code, the other rows (`&> ~/.zshrc`, `>> "$HOME/.zshrc"`, `2>/dev/null >> ~/.zshrc` and the passing ones) pin what holds now: `python3 -m unittest test_work_hooks` from `tests/`
- [x] 1.2 In `global/work_hooks.py` the words of `sed` and the redirections through the readers `tee` uses, the old forms kept; the test file passes
- [x] 1.3 The stand `tests/stands/override-write-forms.py` and the override line of `docs/hooks.md`, which names the read forms and the ways to write outside the guard of the proposal's Out of Scope; the stand prints every check passed

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-override-write-forms` and archive the change with `solo-sdd archive fix-override-write-forms --yes`
