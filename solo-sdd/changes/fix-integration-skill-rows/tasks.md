## 1. Implementation

- [x] 1.1 Rows for the scenarios in `tests/test_integration_skills.py`, and `test_integration_skill_status_rows_property` (Hypothesis: source present, gone or closed x copy unchanged, edited or missing, `update` in between: one row per existing recorded copy, none for a missing copy without a readable source; it fails on the mutation that lists only the laid-out copies); they fail on the current code: `python3 tests/test_integration_skills.py`
- [x] 1.2 In `solo_sdd/layout.py` one list of rows, the laid-out copies and the recorded ones without a source, which `status` and `doctor` both read; `docs/integrations.md` names the rows; the test file passes
- [x] 1.3 The steps in `tests/stands/integration-skills.py`; it prints every check passed

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-integration-skill-rows` and archive the change with `solo-sdd archive fix-integration-skill-rows --yes`
