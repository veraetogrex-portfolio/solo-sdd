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
