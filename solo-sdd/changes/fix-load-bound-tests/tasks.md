## 1. Implementation

- [ ] 1.1 The stand `tests/stands/load-bounds.py`, at most 480 s of load per test, a test cut at that limit counted as failed, its busy processes ended also when the stand is stopped from outside; its run on the code before 1.2 and 1.3 recorded in Result, red or green with the wall seconds; proven by steps 1 and 3 of the Live Scenario
- [ ] 1.2 Rewrite `test_files_run_in_parallel_up_to_jobs` to the overlap of the intervals the two files record by `time.time()`, each waiting for the start of the other (requirement Parallel runs proven by overlap); proven by the two mutations of the runner, named in Result
- [ ] 1.3 Raise to 120 s the timeouts of the hook calls that stand beside a CPU bound in `tests/test_work_hooks.py`: `test_text_in_a_command_that_is_not_plain_long_text_answered_in_time` and `test_secret_file_reads_in_bash_a_long_token_answered_in_time` (requirement A hang guard beside a CPU bound), every other assertion kept; proven by both tests under the load of the stand and by the scenario Slow work: the guard made to repeat its scan once per character fails `test_text_in_a_command_that_is_not_plain_long_text_answered_in_time`

## 2. Acceptance

- [ ] 2.1 Run the Live Scenario (or its Fallback) from verification.md and record the Result, Not Verified and Decisions Without Owner sections
- [ ] 2.2 Run `solo-sdd validate fix-load-bound-tests` and archive the change with `solo-sdd archive fix-load-bound-tests --yes`
