## 1. Implementation

- [x] 1.1 Test rows in `tests/test_integration_run.py` for every scenario of `The base setting is confirmed outside the change`, `An unindexed config without a main checkout` and `An unreadable config outside the change`, and the four new scenarios of `The base of an unindexed config`; the refusal rows fail on the present code. The row `a bare repository`, which sets `core.bare` over a checkout, becomes a worktree of a real `git clone --bare` folder named `.git`. Plus a Hypothesis test `test_the_base_setting_is_confirmed_outside_the_change_property`: generated states of the config (indexed, ignored), the checkout (only, linked worktree), the tip of `origin/HEAD` (no ref, no file, no key, same value, other value) and the main checkout's config (no file, no key, same, other), with `x` at the change's own commit; `tests are optional` is printed only in the states where the requirements let the own value count; boundary states are `@example`s; it fails when the comparison with the tip is removed from `base_setting`
- [x] 1.2 `solo_sdd/review_rules.py`: `base_setting` confirms the value by the main checkout's config or the config at the tip of `origin/HEAD`; `main_checkout` takes a flagged repository with an `index` or a config next to it as a checkout; proven by `/usr/bin/python3 tests/test_integration_run.py`
- [x] 1.3 The new steps of `tests/stands/review-folder-rules.py` and the `review-rules` row of `docs/cli.md`; proven by the stand's last line and step 2 of the Live Scenario

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-review-base-self-set` and archive the change with `solo-sdd archive fix-review-base-self-set --yes`
