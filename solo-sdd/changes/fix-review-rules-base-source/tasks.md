## 1. Implementation

- [ ] 1.1 A row of `ReviewRules` in `tests/test_integration_run.py` for Requirement Rules the change writes: an ignored `solo-sdd/config` in a worktree that sets another `delivery.base` than the main checkout; the command exits 1 with `review rules: delivery.base changed by this change`. It fails on the current code: `python3 -m unittest test_integration_run.ReviewRules` from `tests/`
- [ ] 1.2 Read `delivery.base` from the main checkout when `solo-sdd/config` is not tracked, and compare it with the working copy, in `solo_sdd/review_rules.py`; `python3 -m unittest test_integration_run.ReviewRules` from `tests/` passes

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-review-rules-base-source` and archive the change with `solo-sdd archive fix-review-rules-base-source --yes`
