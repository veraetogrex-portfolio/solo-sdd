## MODIFIED Requirements

### Requirement: Work bounds of the other tests in CPU time
A bound on how long code works on one input in the test files of its scenario Load from other processes SHALL read `cpu()` of `tests/cpu_clock.py` with the margin of the requirement Work bounds in CPU time. A bound that tests a timeout, a kill, a wait or the load itself SHALL stay on wall time, since CPU time does not see a sleeping child left alive or a waiting thread. A parallel run is proven by "Parallel runs proven by overlap".

#### Scenario: Load from other processes
- **WHEN** `tests/test_process_guard.py`, `tests/test_owner_shell_stand.py`, `tests/test_integration_run.py`, `tests/test_sdd_pr.py`, `tests/test_shared_duty_stand.py`, `tests/test_sdd_dispatch.py`, `tests/test_update_check.py`, `tests/test_sdd_worktree.py` and `tests/test_runner.py` run while twice as many busy processes as the machine has cores share its CPUs
- **THEN** every test in them passes

#### Scenario: Super-linear work
- **WHEN** `pg.forbidden` is made to rescan the rest of the line three times per character
- **THEN** `test_shell_forms_the_text_cut_cannot_read_a_long_line` of `tests/test_process_guard.py` fails on its 1 s CPU bound

#### Scenario: Super-linear grading
- **WHEN** `read` of `tests/stands/shared-duty.py` is made to rescan the rest of the text once per four characters
- **THEN** `test_long_marker_run_is_read_fast` of `tests/test_shared_duty_stand.py` fails on its 1 s CPU bound

#### Scenario: A kept wall bound under load
- **WHEN** a kept wall bound runs while twice as many busy processes as cores share the CPUs
- **THEN** it passes, and its loaded wall seconds are recorded; one that fails there becomes a new change and is not moved to CPU time

#### Scenario: A kill test
- **WHEN** the test of a background job killed when the shell ends runs
- **THEN** its 10 s bound reads `time.monotonic()`, not `cpu()`, and the same holds for every bound of `tests/test_integration_run.py` and the stuck-limit wait of `tests/test_sdd_pr.py`

#### Scenario: Timeout and wait tests
- **WHEN** the timeout and wait tests of `tests/test_sdd_dispatch.py`, `tests/test_update_check.py` and `tests/test_sdd_worktree.py` and the loaded release tests of `tests/test_runner.py` run
- **THEN** each of their bounds reads `time.monotonic()`, not `cpu()`

## ADDED Requirements

### Requirement: Parallel runs proven by overlap
A test that `tests/run.py` runs files side by side SHALL read the start and end each file records of its own body by `time.time()`, a clock all processes share: with `--jobs 2` the two intervals overlap, with `--jobs 1` they do not. Each body SHALL wait for the start of the other, at most 60 s with `--jobs 2` and 2 s with `--jobs 1`: a late start does not hide the overlap. The test SHALL assert no upper bound on its wall time.

#### Scenario: A loaded computer
- **WHEN** the test runs while four times as many busy processes as the machine has cores share its CPUs
- **THEN** it passes

#### Scenario: A runner that runs one file at a time
- **WHEN** the runner is made to ignore `--jobs` and run the files in turn
- **THEN** the test fails

#### Scenario: A runner that ignores the limit
- **WHEN** the runner is made to run all files at once whatever `--jobs` says
- **THEN** the test fails on `--jobs 1`

### Requirement: A hang guard beside a CPU bound
The timeout of a subprocess call of a hook test whose work a CPU bound measures SHALL be at least 10 times that bound in seconds of wall time and at least 120 s: it ends a hang, and the CPU bound judges the work.

#### Scenario: Load without a hang
- **WHEN** the tests of `tests/test_work_hooks.py` with such a timeout run while four times as many busy processes as cores share the CPUs
- **THEN** none ends by its timeout

#### Scenario: Slow work
- **WHEN** the guard is made to repeat its scan once per character
- **THEN** the test fails on the CPU bound or, for a run that does not end, on the timeout
