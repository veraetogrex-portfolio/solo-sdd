## 1. Implementation

- [ ] 1.1 Tests named after the requirements: a row or a case for every scenario of the two ADDED requirements, for `merge` and `land` with the fake `gh` in `tests/test_sdd_pr.py`, for `land-local` with real git in `tests/test_sdd_dispatch.py`; hostile chains (a loop, an absolute and a `../` target) included; those that expect code 8 fail on the current code
- [ ] 1.2 The comparison by path in `global/sdd_pr.py` (one reader of a head file for `AGENTS.md`, its other spellings and every link and file of its chain; a failed read gives code 1 as today), used by `owner_paths` before the merge and by `transfer_hits` before the transfer; proven by the rows
- [ ] 1.3 The comparison after the merge in `land_local` of `global/sdd_dispatch.py`, with the rollback it already has; proven by the `land-local` cases of 1.1; the `delivery.owner-only` row of `docs/settings.md` names the two new cases; the stand `tests/stands/owner-gate-agents-link.py`, proven by its run

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-owner-gate-agents-link` and archive the change with `solo-sdd archive fix-owner-gate-agents-link --yes`
