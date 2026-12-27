# Tasks

## 1. Fix

- [ ] 1.1 **Requirement: Named classes in the ignore list**: a property-based test (the requirement name in the test name; Hypothesis, `max_examples=60`) in `tests/test_settings.py` over items made of class pieces (`[:upper:]`, `]`, `!`, `^`, `/`, a range, an open range `A-`, an open `[`) put in place of letters of the process paths: an item `git check-ignore --no-index` of a real repository says hides one is refused; one git call per example; it fails on the current code and when the reader of `[:` is dropped. The other scenarios are rows of the existing table; `*[` accepted fails on the current code
- [ ] 1.2 The class reader in the shared block of `solo_sdd/settings.py`, `ignore_hides` splitting the item outside classes only and an item with an unclosed `[` hiding nothing; the `git.ignore` row of `docs/settings.md` says so; its copies written by `scripts/sync_blocks.py`. The stand `tests/stands/settings-gitignore.py` gets rows for the first, fourth and sixth scenarios through the command

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-ignore-class-names` and archive the change with `solo-sdd archive fix-ignore-class-names --yes`
