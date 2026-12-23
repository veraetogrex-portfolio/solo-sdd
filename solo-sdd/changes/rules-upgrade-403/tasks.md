## 1. Implementation

- [x] 1.1 Scenarios Rulesets not in the plan and Another 403 of the rules request: the fake gh writes a rules or branch failure file's text when it starts with `gh: `; a test in `MergeGateSettings` runs `wait` and `merge` under `require-ci: off` with no checks, once with the plan 403 text (`CI: none`, code 0, one merge request) and once with each other 403 text (warning, `infra`, code 4, no merge request); on the current code the plan case fails
- [x] 1.2 `required_checks` in `global/sdd_pr.py` counts the plan 403 of the rules request as an empty rule list and still reads `branches/<branch>`; the test of 1.1 and `tests/test_sdd_pr.py` pass
- [x] 1.3 `python3 tests/run.py --jobs 5 --affected global/sdd_pr.py tests/test_sdd_pr.py`, then `python3 tests/run.py --jobs 5 --tier slow` once; both exit 0, and `python3 -m pyflakes solo_sdd global scripts sync.py` prints nothing

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate rules-upgrade-403` and archive the change with `solo-sdd archive rules-upgrade-403 --yes`
