## MODIFIED Requirements

### Requirement: Tiers in the runner
`tests/run.py --tier fast|slow|release` SHALL set `SOLO_SDD_TESTS` for every file it runs; without `--tier` the tier is `slow`, with `--affected` too. In the `fast` tier no marked test runs, and an unmarked test over 2 s of CPU time (by `tests/cpu_clock.py`) or 30 s of wall time SHALL fail the run with the line `<test> used <cpu> s of CPU and <wall> s of wall, over the 2 s CPU or 30 s wall of the fast tier`. After the summary line the runner SHALL print the line `skipped: <m>`.

#### Scenario: The fast tier
- **WHEN** the runner runs `--tier fast`
- **THEN** no test marked `slow` or `release` runs, and the line `skipped: <m>` after the summary counts them

#### Scenario: A slow unmarked test
- **WHEN** an unmarked test spins 3 s of CPU time in the `fast` tier
- **THEN** the runner ends with code 1 and prints its line `<test> used <cpu> s of CPU and <wall> s of wall, over the 2 s CPU or 30 s wall of the fast tier`

#### Scenario: A sleeping unmarked test
- **WHEN** an unmarked test sleeps 31 s in the `fast` tier
- **THEN** the runner ends with code 1 and prints its line with the CPU and wall seconds

#### Scenario: A loaded machine
- **WHEN** an unmarked test uses 0.5 s of CPU time and runs 3 s because other processes load the machine
- **THEN** no fast-tier check fails it

#### Scenario: An unreadable timer row
- **WHEN** a timer row of a test file cannot be read as `<wall>\t<cpu>\t<skipped 0|1>\t<test id>`
- **THEN** the run fails and names the row, instead of leaving it out

#### Scenario: Affected files
- **WHEN** the runner runs `--affected solo_sdd/cli.py` without `--tier`
- **THEN** the `slow` tests of the files the map names for it run, and their `release` tests are skipped

#### Scenario: A file without unittest tests
- **WHEN** a test file has no unittest test case, as `tests/test_work_hooks.py` before `hooks-test-unittest`
- **THEN** it runs as a whole in every tier, its line shows its seconds, and no fast-tier check fails it
