## ADDED Requirements

### Requirement: Work bounds in CPU time
A bound a hook test asserts on how long the guard works on one input SHALL read the shared helper `tests/cpu_clock.py`: the CPU seconds of `time.process_time()` plus the user and system seconds of `resource.getrusage(RUSAGE_CHILDREN)`, a delta across the run, so a child the test waited for counts and sleep does not. Its value SHALL stay, so busy processes up to twice the machine's cores SHALL NOT fail it.

#### Scenario: Load from other processes
- **WHEN** the history-guard test of a broken input in an assignment runs while twice as many busy processes as the machine has cores share its CPUs
- **THEN** it passes, though its wall time is over its 10 s bound

#### Scenario: Super-linear work
- **WHEN** the guard's parse of that input is made to repeat its scan once per character
- **THEN** the test fails on its 10 s bound

#### Scenario: Sleep and spin
- **WHEN** the helper reads a child that spins 1 s and a child that sleeps 1 s
- **THEN** it reads 0.8-1.3 s for the spin and under 0.2 s for the sleep
