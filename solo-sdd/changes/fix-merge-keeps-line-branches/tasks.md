## 1. Implementation

- [ ] 1.1 Tests in `tests/test_sdd_pr.py` named after `Line branches stay after a merge`, one row per scenario; the rows of kept branches fail on the present code. A Hypothesis test of the same name over base, promote entries (with `*` too), `origin/HEAD` and the head name, where the head equals a protected name or only starts like one: a line branch is never deleted, any other is; it fails with the line-branch check removed. Examples call the function, no process per example
- [ ] 1.2 `global/sdd_pr.py`: one function says whether a branch is a line branch by the main folder's settings and `origin/HEAD`; `cmd_merge` and `cmd_land` ask it before a deletion; proven by `/usr/bin/python3 tests/test_sdd_pr.py`
- [ ] 1.3 `tests/stands/delivery-branches.py`: `delivery.merge-by: agent` in its config and the promotion merge step; the `delivery.delete-branch` row of `docs/settings.md` names line branches; proven by the stand's last line and step 2 of the Live Scenario

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-merge-keeps-line-branches` and archive the change with `solo-sdd archive fix-merge-keeps-line-branches --yes`
