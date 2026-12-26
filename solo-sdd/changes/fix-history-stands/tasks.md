## 1. Implementation

- [ ] 1.1 The table for `own-debugging.py`, `owner-traces-in-rules.py` and `slow-tests-cost.py`: which checks still mean something and which test holds each; the missing ones added to existing tests, proven by a mutation that makes each fail; then the stand deleted or cut to those checks; the counter of `slow-tests-cost.py` that `tests/test_shared_repo.py` imports (`counts`, `lost`) moves into that test file, since the MODIFIED requirement No check lost needs it, while its timing helper `touched` and the test of it go with the timing against the old base; the `tests/affected.json` key of the stand and the docstring mentions go too; a product defect a check shows moves that check, by name, into a new change named in Decisions Without Owner and the report, and the rest of the stand exits 0
- [ ] 1.2 The same for `repo-own-format.py` and `vendor-to-integrations.py`; the reason `vendor-to-integrations.py` ran over 100 s is named in Result, and a kept stand ends within 60 s by the time Live Scenario step 2 records

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-history-stands` and archive the change with `solo-sdd archive fix-history-stands --yes`
