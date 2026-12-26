## 1. Implementation

- [ ] 1.1 Tests named after the requirements: rows for `merge` and `land` with the fake `gh` in `tests/test_sdd_pr.py`, and the `land-local` cases with real git in `tests/test_sdd_dispatch.py`, failing on the current code
- [ ] 1.2 The comparison by path in `global/sdd_pr.py` (one reader of a head file for `AGENTS.md`, its other spellings and its link target; a failed read gives code 1 as today); proven by the rows
- [ ] 1.3 The comparison after the merge in `land_local` of `global/sdd_dispatch.py`, with the rollback it already has; proven by the tests; `docs/settings.md` names the two new cases where it names the check; the stand `tests/stands/owner-gate-agents-link.py`, proven by its run

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-owner-gate-agents-link` and archive the change with `solo-sdd archive fix-owner-gate-agents-link --yes`
