## 1. Implementation

- [ ] 1.1 Test rows in `tests/test_integration_run.py` for every scenario of `The base setting is confirmed outside the change` and the three new scenarios of `The base of an unindexed config`; the refusal rows fail on the present code. The row `a bare repository`, which sets `core.bare` over a checkout, becomes a worktree of a real `git clone --bare` folder named `.git`
- [ ] 1.2 `solo_sdd/review_rules.py`: `base_setting` confirms the value by the main checkout's config or the config at the tip of `origin/HEAD`; `main_checkout` takes a flagged repository with an `index` or a config next to it as a checkout; proven by `/usr/bin/python3 tests/test_integration_run.py`
- [ ] 1.3 The new steps of `tests/stands/review-folder-rules.py` and the `review-rules` row of `docs/cli.md`; proven by the stand's last line and step 2 of the Live Scenario

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-review-base-self-set` and archive the change with `solo-sdd archive fix-review-base-self-set --yes`
