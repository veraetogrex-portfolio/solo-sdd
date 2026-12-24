## 1. Implementation

- [ ] 1.1 A test of Requirement The base of an unindexed config, `ReviewRules.test_base_of_an_unindexed_config` in `tests/test_integration_run.py`, one row per scenario except the worktree without the config, which the stand of 1.3 checks, each run in a worktree of a temporary repository; the rows of the moved base, a value on one side only, the index drop, the deleted tracked config and the broken config fail on the current code, the other rows guard what works: `/usr/bin/python3 -m unittest test_integration_run.ReviewRules` from `tests/`
- [ ] 1.2 In `solo_sdd/review_rules.py` add one function that gives `delivery.base`, for the base ref: of the main checkout when the config is not in the index of a linked worktree (its git folder is not the common one, and the common one is named `.git` and is not bare), else of the working copy; it refuses a worktree file with another value and an unreadable config. The check of a diff that changes the config stays and compares with the worktree's own value; the command of 1.1 passes
- [ ] 1.3 A step 5 in `tests/stands/review-folder-rules.py` that runs the real `solo-sdd review-rules` in a worktree with an ignored config: the moved base, then no config; and in the `review-rules` row of `docs/cli.md` the text that a worktree whose `solo-sdd/config` git does not track takes `delivery.base` from the main checkout's

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario from `verification.md` and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-review-rules-base-source` and archive the change with `solo-sdd archive fix-review-rules-base-source --yes`
