## ADDED Requirements

### Requirement: Work bounds of the other tests in CPU time
A bound on how long code works on one input in `tests/test_process_guard.py`, `tests/test_owner_shell_stand.py`, `tests/test_integration_run.py` and `tests/test_sdd_pr.py` SHALL read `cpu()` of `tests/cpu_clock.py` with the margin of the requirement Work bounds in CPU time. A bound that tests a timeout or a kill of a process SHALL stay on wall time, since CPU time does not see a sleeping child left alive.

#### Scenario: Load from other processes
- **WHEN** those four files run while twice as many busy processes as the machine has cores share its CPUs
- **THEN** every test in them passes

#### Scenario: Super-linear work
- **WHEN** `pg.forbidden` is made to rescan the rest of the line three times per character
- **THEN** `test_shell_forms_the_text_cut_cannot_read_a_long_line` of `tests/test_process_guard.py` fails on its 1 s CPU bound

#### Scenario: A kept wall bound under load
- **WHEN** a kept wall bound runs while twice as many busy processes as cores share the CPUs
- **THEN** it passes, and its loaded wall seconds are recorded; one that fails there becomes a new change and is not moved to CPU time

#### Scenario: A kill test
- **WHEN** the test of a background job killed when the shell ends runs
- **THEN** its 10 s bound reads `time.monotonic()`, not `cpu()`, and the same holds for every bound of `tests/test_integration_run.py` and the stuck-limit wait of `tests/test_sdd_pr.py`
