# hooks-tests Specification

## Purpose
The hook tests are unittest methods that call the hook logic in the process, so one scenario runs alone and a failure hides no other test.

## Requirements

### Requirement: Hook tests as unittest
`tests/test_work_hooks.py` SHALL be a unittest module with one test method per scenario that calls the hook logic in the process, plus at least one and at most three runs of the real `global/work_hooks.py` entry point for each command its `main` dispatches and the previous script ran. A failing test SHALL NOT stop the later ones.

#### Scenario: One scenario alone
- **WHEN** `python3 -m unittest test_work_hooks.<Class>.<test>` runs from `tests/`
- **THEN** only that test runs

#### Scenario: Two failures
- **WHEN** two guard scenarios fail
- **THEN** the run reports both

#### Scenario: Entry-point runs
- **WHEN** the stand counts the runs of `global/work_hooks.py` as a process per command
- **THEN** every command the previous script ran has one to three, and no command has more

### Requirement: Isolated in-process calls
An in-process call SHALL run with the hook module's `HOME` and `STATE`, the environment and stdin patched for its test and restored when the test ends, its stdout captured; no test SHALL see another test's hook state, environment or temporary HOME.

#### Scenario: A variable set by one test
- **WHEN** one test sets `SOLO_SDD_EXPENSIVE_OK=1` for its call and a later test calls the guard without it
- **THEN** the later test's call sees no `SOLO_SDD_EXPENSIVE_OK`

### Requirement: Every hook check kept
Every check of the previous script SHALL be held by the new module: it SHALL hold at least as many assertions, and every hook mutant of the stand's fixed list that the previous script fails on SHALL fail it too. Every temporary HOME a test creates SHALL be removed when the test ends, also when it fails.

#### Scenario: Leftover folders
- **WHEN** the module runs to the end
- **THEN** no new `wh-home-*` folder stays in the temporary folder

#### Scenario: A failing test
- **WHEN** a test fails after creating its temporary HOME
- **THEN** that HOME is removed

#### Scenario: A hook mutant
- **WHEN** the stand runs the previous script and the new module against a copy of `global/work_hooks.py` with one guard rule disabled
- **THEN** both fail

### Requirement: Work bounds in CPU time
A bound a hook test asserts on how long the guard works on one input SHALL read the shared helper `tests/cpu_clock.py`: the CPU seconds of `time.process_time()` plus the user and system seconds of `resource.getrusage(RUSAGE_CHILDREN)`, a delta across the run, so a child the test waited for counts and sleep does not. Each bound SHALL be at least 2.5 times the quiet CPU of its slowest row (busy mixed cores raise CPU time up to 1.8 times), so busy processes up to twice the cores SHALL NOT fail it.

#### Scenario: Load from other processes
- **WHEN** the history-guard test of a broken input in an assignment runs while twice as many busy processes as the machine has cores share its CPUs
- **THEN** it passes, though its wall time is over 10 s

#### Scenario: Super-linear work
- **WHEN** the guard's parse of that input is made to repeat its scan once per character
- **THEN** the test fails on its 20 s bound

#### Scenario: Sleep and spin
- **WHEN** the helper reads a child that spins 1 s and a child that sleeps 1 s
- **THEN** it reads 0.8-1.3 s for the spin and under 0.2 s for the sleep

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
