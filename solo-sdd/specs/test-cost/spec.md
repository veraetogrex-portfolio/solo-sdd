# test-cost Specification

## Purpose
solo-sdd's own slow tests keep every check while their setup, examples and waits cost less.

## Requirements

### Requirement: Shared repository fixtures
A test class of the `tests/test_sdd_*.py` files or `tests/test_publish_first.py` with more than one test whose tests each build the same git fixture with more than one git command SHALL build it at most once per process through `tests/shared_repo.py` and give each test its own copy of the whole fixture folder (every repository, remote and worktree in it); no test SHALL see another test's changes, and no path inside a copy SHALL point into the template or another copy.

#### Scenario: Two tests of one class
- **WHEN** the first test of a class commits, adds an untracked file and pushes to the remote in its copy
- **THEN** the second test's copy has no such commit, file or pushed ref

#### Scenario: A fixture with a remote and a worktree
- **WHEN** the fixture holds a bare remote and a linked worktree
- **THEN** the copy's `origin` URL and its worktree's `gitdir` point inside the copy

#### Scenario: A fixture that cannot be copied
- **WHEN** a class's fixture holds a path outside its folder that `tests/shared_repo.py` cannot rewrite
- **THEN** that class keeps building its fixture per test, and verification.md names it

### Requirement: Example budgets
A property test of solo-sdd's suite, `tests/test_work_hooks.py` excepted, that starts a process or creates a repository per example SHALL state two example counts through `tests/marks.py`: its current count as the full one and a reduced one of at least 20 (or the full count when smaller). The `release` tier SHALL run the full count; the `fast` and `slow` tiers and a run with no `SOLO_SDD_TESTS` SHALL run the reduced one.

#### Scenario: A round
- **WHEN** `test_abandoned_claims_property` runs in the `slow` tier
- **THEN** it runs the reduced count, and in the `release` tier the full count of 120

#### Scenario: A direct run
- **WHEN** `python3 tests/test_sdd_dispatch_plan.py` runs with no `SOLO_SDD_TESTS`
- **THEN** its budgeted property tests run the reduced count

### Requirement: Short real timeouts
A test of a real timeout SHALL set the lowest value its setting accepts: at most 0.2 s for a module constant the test patches (`setup_detect.TIMEOUT`, `sdd_worktree.AFTER_LIMIT`), 1 s for a setting of whole seconds (`SDD_DISPATCH_TIMEOUT`, `sdd_eval.py --timeout`), whose parsing SHALL NOT change. A test that fails at that value in any of 5 runs on the owner's machine SHALL keep its previous value, named in verification.md.

#### Scenario: A patched constant
- **WHEN** `test_setup_detect` `test_gh_timeout` runs
- **THEN** `TIMEOUT` is at most 0.2 s and the protection is still `unknown`

#### Scenario: A whole-second setting
- **WHEN** `LandTest.test_command_timeouts_a_hanging_git_step_in_land_local` runs
- **THEN** `SDD_DISPATCH_TIMEOUT` is `1` and the test checks `timeout after 1 s`, unless 5 runs showed it fails at 1 s

### Requirement: No check lost
A change that edits test files only to lower their cost SHALL keep every test method and every assertion of the files it edits; only fixtures, example counts and timeout values change, and an asserted timeout text follows its new value.

#### Scenario: Counts before and after
- **WHEN** the counter in `tests/test_shared_repo.py` counts, by Python's `ast`, the `test_` methods and the `assert` statements and `self.assert*` calls per edited file in the sources before and after such a change
- **THEN** equal counts give no file, and a file whose counts differ is named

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
