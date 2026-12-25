# test-cost Delta

## ADDED Requirements

### Requirement: Budget form checked
In every tier `tests/run.py` SHALL fail a test file, `tests/test_work_hooks.py` excepted, and print the file, the test, the property and its count, when a property test it ran there started a process or created a repository in at least two of its examples and at least a tenth of them, and its `max_examples` is not a value `marks.examples` returned. It SHALL decide by what the run started, not by the text of the test, and SHALL NOT run a test a second time for it.

#### Scenario: A new property test with a fixed count
- **WHEN** a property test with `max_examples=60` that runs `git` per example, itself, through a function it calls or in a strategy it draws from, or a state machine whose rule does so, is added to a test file
- **THEN** the run of that file ends with code 1 and a line naming the file, the test, the property and `60`; with the count from `marks.examples(60)` it passes. A process started through `subprocess`, `os.fork`, `os.posix_spawn` or `os.system` counts; one of `multiprocessing`'s `spawn` method raises no audit event of Python and is not seen

#### Scenario: The same number written by hand
- **WHEN** a property test with `max_examples=20` starts a process per example in a file where `marks.examples(60)` returned 20
- **THEN** the run fails naming it: the value is known by where it came from, not by its size

#### Scenario: A property test with no count
- **WHEN** a property test with no `max_examples` starts a process per example
- **THEN** the run fails naming it and Hypothesis's default count

#### Scenario: A repository copied without a process
- **WHEN** a property test with a fixed count copies a folder that holds a git repository per example and starts no process
- **THEN** the run fails naming it: a new folder named `objects`, which every git repository holds, counts as a repository, and a bare `.git` folder or an `objects` folder that was there already does not

#### Scenario: A test that starts nothing
- **WHEN** a property test with `max_examples=300` calls only functions of the package that start no process
- **THEN** the run passes it

#### Scenario: A test that rarely starts a process
- **WHEN** a property test with `max_examples=200` starts a process in 4 of its examples, or only in the first one, which builds a shared fixture
- **THEN** the run passes it: the full count costs a few starts

#### Scenario: The excepted file
- **WHEN** `tests/test_work_hooks.py` holds a property test with a fixed count that starts a process per example
- **THEN** the run passes it

### Requirement: Drawn scripts leave nothing behind
A test or a stand that runs scripts drawn by a generator, or hostile ones, and starts them itself SHALL do so through one helper of `tests/`. It SHALL give the script a process group of its own and a closed stdin, limit what each process writes to one file, output included, wait at most 2 s for the group once the script ends, and end the whole group then, at a timeout and at an error. A timeout SHALL be raised after the group is gone. A child that leaves the group (`setsid`) is not drawn.

#### Scenario: A child outlives the shell
- **WHEN** the helper runs `sleep 30 & echo ok`, or a script that copies a file into itself in the background, with a timeout of one second or a longer one
- **THEN** it returns the output within 5 seconds, since the script itself ended in time, and no process of the group is left

#### Scenario: A script that never ends
- **WHEN** the helper runs `sleep 30` with a timeout of one second, or a script that is still starting processes when the timeout comes
- **THEN** it raises `subprocess.TimeoutExpired`, and no process of the group is left

#### Scenario: Output without end
- **WHEN** a script prints without end or copies a file into itself in the foreground
- **THEN** the file size limit, 1 MiB unless the caller names another, ends the writer: the output returned is at most the limit, and a file at most the limit for each process that wrote to it

#### Scenario: Output of a late child
- **WHEN** a child of the script prints 0.3 s after the script ended
- **THEN** the output returned holds it

#### Scenario: The property test of the guard
- **WHEN** Text in a command that is not plain runs its drawn scripts
- **THEN** each goes through the helper, and the test, over the 2 s of CPU of the fast tier, runs from the `slow` tier
