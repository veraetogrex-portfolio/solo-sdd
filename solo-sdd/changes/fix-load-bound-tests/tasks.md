## 1. Implementation

- [ ] 1.1 Rewrite `test_files_run_in_parallel_up_to_jobs` to the overlap of recorded intervals (requirement Parallel runs proven by overlap); proven by the two mutations of the runner, named in Result
- [ ] 1.2 Raise the timeouts of the hook calls that stand beside a CPU bound in `tests/test_work_hooks.py` (requirement A hang guard beside a CPU bound), every other assertion kept; proven by the tests of the file and by the scenario Slow work: the guard made to repeat its scan once per character fails the test
- [ ] 1.3 The stand `tests/stands/load-bounds.py`, at most 60 s of load per test, its busy processes ended also when it is interrupted; proven by its run

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-load-bound-tests` and archive the change with `solo-sdd archive fix-load-bound-tests --yes`
