## MODIFIED Requirements

### Requirement: Replay copy per change
`sdd-eval.py setup <set> --config <file> --out <folder>` SHALL create a separate project copy for every change: a `git clone` of the main folder on the change base, without a remote and tags, in `<folder>/<id>`, carry over the project documents and the change state before code, then run `prepare`. An existing copy folder gives code 2. Two `setup` runs with one set and configuration SHALL give the same `HEAD` and tree hash of `solo-sdd/` in every copy.

#### Scenario: What goes into a copy
- **WHEN** `setup` created a change copy
- **THEN** it got: `CLAUDE.md` and the top-level files of `solo-sdd/` (`project.md` and others); the main folder's `AGENTS.md`, where the "Delivery" section lines are replaced with "Mode: local", the "Working copy" section with the configuration lines, and `Orchestrators:` with 1; the main folder's `solo-sdd/specs` without the requirements this change added (`ADDED`), and a capability without remaining requirements is deleted; the folders of the direct dependencies from the change's `Depends On` in `solo-sdd/changes/archive/` (other archived changes do not get into the copy); the change folder from the archive in `solo-sdd/changes/<id>` in the state before code (all tasks unchecked, in `verification.md` the sections `Result`, `Not Verified` and `Decisions Without Owner` empty, no `CLAIM` and `WAITING`); other git-ignored documents of the main folder (`docs/*`)

#### Scenario: The copy mark and the output
- **WHEN** the copy is prepared
- **THEN** `<folder>/<id>/.sdd-eval` (JSON, excluded from git through `info/exclude`) records the configuration name, `id`, `oracle`, `project`, the `spec after the change` lines, `answers` and `oracle_prepare`: `run` reads them before the launch; the setup record `<folder>/runs/<id>.setup.json`, outside the copy and written together with `.sdd-eval` before `prepare`, holds what `metrics` and `compare` read: `oracle`, `project`, `main` (the main branch), `tests`, `oracle_prepare`, `spec_notes` (the `spec after the change` lines) and `test_command`, the test command of the copy's `AGENTS.md` (`null` when it has none); `setup` prints the line `<id> <HEAD> <solo-sdd hash>`

#### Scenario: A repeated setup
- **WHEN** `setup` runs twice on one set and configuration into different folders
- **THEN** copies of the same name have the same `git rev-parse HEAD` and tree hash of `solo-sdd/`

#### Scenario: The delta changes an existing requirement
- **WHEN** the change delta has `MODIFIED`, `REMOVED` or `RENAMED`
- **THEN** the spec in the copy stays as in the main folder, `setup` prints the line `spec after the change: <id> <requirement>`, and the same line gets into the `compare` report

#### Scenario: The preparation failed
- **WHEN** `prepare` in a copy ended with non-zero
- **THEN** `setup` names the change and the last output lines and ends with code 3, the other copies stay

### Requirement: Oracle tests and comparison
`sdd-eval.py compare <folder> --a <label>... --b <label>...` SHALL for every copy of every run lay the oracle commit's test files over the result in a temporary worktree and run the copy's `AGENTS.md` test command recorded at setup. A change SHALL count as done if it is merged into the copy's main branch and the oracle tests passed; a test that cannot find the needed module or export SHALL count as failed, not skipped. If a configuration has fewer than two runs, `compare` SHALL end with code 2.

#### Scenario: Where runs are looked up
- **WHEN** a run label is named
- **THEN** the log is looked up in `<folder>/runs/` and in `<folder>/*/runs/`: the second run goes on new copies in a neighbouring folder; every label counts once, however many times it is named, and a configuration's runs are counted by different labels

#### Scenario: The result to lay over
- **WHEN** `compare` lays over the oracle tests
- **THEN** the result is the last commit of the copy's main branch, the test files come from the change's oracle commit; the worktree is prepared by `sdd-worktree.py setup` and gets links to the ignored `prepare` results of the copy; the test command is the first backquoted value of the `Tests` row of the `AGENTS.md` section "Commands" of the copy at setup, taken from the setup record, with the test file paths appended

#### Scenario: An oracle_prepare failure
- **WHEN** `oracle_prepare` ended with non-zero or by the deadline
- **THEN** the tests do not run, the change is not done in this run, the line `oracle_prepare: code <N>` or `oracle_prepare: timeout <N> s` is among the failures

#### Scenario: No test command
- **WHEN** the setup record of a copy in the run log is missing or unreadable, or it holds no command, the command is a chain (`&&`, `||`, `;`, `|`: the files would reach only the last link) or `git` fails on the copy
- **THEN** code 3 with the copy name, no report, this is not a change failure

#### Scenario: Report content
- **WHEN** `compare` finished successfully
- **THEN** the report holds: a table by change (done with its path mark in each run, time, cost), totals by configuration (cost `n/a` if a copy has none), the list of flipped changes (done in all runs of one configuration and not done in at least one run of another) with the names of the failed oracle tests, the `Path:` list, and the `spec after the change` lines

#### Scenario: Merged, oracle red
- **WHEN** a change is merged in a run, and the oracle tests fail on the result
- **THEN** the table shows `merged, oracle red` for the change with the names of the failed tests, it does not count as done

#### Scenario: One run per configuration
- **WHEN** one label is passed for `--b`
- **THEN** `compare` ends with code 2 and the line `2 or more runs needed: b`

#### Scenario: An edited Tests row
- **WHEN** the replayed run changed the `Tests` row of the copy's `AGENTS.md` to `true`
- **THEN** `compare` runs the command recorded at setup, and a failing oracle test counts as failed

#### Scenario: An edited copy mark
- **WHEN** the replayed run changed any field of the copy's `.sdd-eval`, or deleted the file
- **THEN** `compare` takes every field the setup record holds from that record, the `spec after the change` lines of the report included, and a failing oracle test counts as failed
