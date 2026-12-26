## 1. Implementation

- [x] 1.1 Tests named after the three requirements in `tests/test_init.py` and `tests/test_process_cli.py`, rows of tables, failing on the current code; one Hypothesis test of `init --yes` named after "A path blocked by a file" and "Rules through a link to a new file": each needed folder and `AGENTS.md` absent, there, a file, a link to a file, to a new path or outside, giving exit 1 with an unchanged tree or exit 0 with a second run that changes nothing; proven by failing when the folder check of `init` is removed
- [x] 1.2 The fix in `solo_sdd/init.py`, `solo_sdd/process_cli.py` and the shared folder check in `solo_sdd/settings.py`; proven by those tests and by the existing link tests with every assertion kept
- [x] 1.3 The stand `tests/stands/blocked-paths.py`; proven by its run on the tree and on 866ff28

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-init-new-blocked-paths` and archive the change with `solo-sdd archive fix-init-new-blocked-paths --yes`
