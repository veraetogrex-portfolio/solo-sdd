## 1. Implementation

- [x] 1.1 Rows in the review rules tests of `tests/test_integration_run.py` for every new scenario, and the property test of The base setting is confirmed outside the change extended by a pushed own branch and the local default branch as a source (it fails without the local default branch, and when a local base counts beside a remote); the rows of the four cases fail on the current code: `python3 tests/test_integration_run.py`. Six older rows of a base set to an own branch, `@`, `HEAD` or a detached one get a repository without a local `main`, two get `origin/dev`; their assertions stay
- [x] 1.2 In `solo_sdd/review_rules.py` the local default branch as a source, the base from `origin` when it has branches, the check of the commits between the base and `HEAD`, the `base not confirmed` line; `python3 tests/test_integration_run.py` passes
- [x] 1.3 `docs/cli.md`, the report line of step 7a in `skills/spec-next/acceptance.md`, its text in `tests/test_skill_commands.py`, and step 9 of `tests/stands/review-folder-rules.py`, which prints every check passed

## 2. Acceptance

- [x] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-review-base-unconfirmed` and archive the change with `solo-sdd archive fix-review-base-unconfirmed --yes`
