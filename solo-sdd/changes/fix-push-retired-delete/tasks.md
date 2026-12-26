## 1. Implementation

- [ ] 1.1 A test named after the requirement next to the tests of "An unreachable copy is not a deleted one" in `tests/test_sync.py`, failing on the current code; skipped for root, whom the mode does not stop
- [ ] 1.2 The fix in `retire` of `solo_sdd/layout.py`; proven by that test and the existing tests of retired copies with every assertion kept
- [ ] 1.3 The stand `tests/stands/retired-delete.py`; proven by its run on the tree and on 866ff28

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-push-retired-delete` and archive the change with `solo-sdd archive fix-push-retired-delete --yes`
