# test-cost Delta

## ADDED Requirements

### Requirement: Budget form checked
A test of the suite SHALL fail, naming the file and the test, when a property test outside `tests/test_work_hooks.py` starts a process or creates a repository per example and its `max_examples` does not come from `tests/marks.py`. It SHALL decide by what a run of the test starts, not by its text alone.

#### Scenario: A new property test with a fixed count
- **WHEN** a property test with `max_examples=60` that runs `git` per example is added to a test file
- **THEN** the check fails naming it; with the count from `marks.examples(60)` it passes

#### Scenario: A test that starts nothing
- **WHEN** a property test with `max_examples=300` calls only functions of the package that start no process
- **THEN** the check passes it

### Requirement: Drawn scripts leave nothing behind
A test or a stand that runs scripts drawn by a generator, or hostile ones, SHALL run them in a process group of their own through one helper, which at the end and at a timeout ends the whole group, and SHALL limit the size of a file they write. A child that leaves the group (`setsid`) is not drawn.

#### Scenario: A child outlives the shell
- **WHEN** the helper runs `sleep 30 & echo ok` or a script that copies a file into itself, with a timeout of one second or without reaching it
- **THEN** it returns within 5 seconds, and no process of the group is left

#### Scenario: The property test of the guard
- **WHEN** Text in a command that is not plain runs its drawn scripts
- **THEN** each goes through the helper
