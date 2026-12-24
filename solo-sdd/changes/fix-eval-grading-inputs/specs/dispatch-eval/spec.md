## MODIFIED Requirements

### Requirement: Oracle tests and comparison
`sdd-eval.py compare <folder> --a <label>... --b <label>...` SHALL for every copy of every run lay the oracle commit's test files over the result in a temporary worktree and run the copy's `AGENTS.md` test command recorded at setup. A change SHALL count as done if it is merged into the copy's main branch and the oracle tests passed; a test that cannot find the needed module or export SHALL count as failed, not skipped. If a configuration has fewer than two runs, `compare` SHALL end with code 2.

#### Scenario: Where runs are looked up
- **WHEN** a run label is named
- **THEN** the log is looked up in `<folder>/runs/` and in `<folder>/*/runs/`: the second run goes on new copies in a neighbouring folder; every label counts once, however many times it is named, and a configuration's runs are counted by different labels

#### Scenario: The result to lay over
- **WHEN** `compare` lays over the oracle tests
- **THEN** the result is the last commit of the copy's main branch, the test files come from the change's oracle commit; the worktree is prepared by `sdd-worktree.py setup` and gets links to the ignored `prepare` results of the copy; the test command is the first backquoted value of the `Tests` row of the `AGENTS.md` section "Commands" of the copy, with the test file paths appended

#### Scenario: An oracle_prepare failure
- **WHEN** `oracle_prepare` ended with non-zero or by the deadline
- **THEN** the tests do not run, the change is not done in this run, the line `oracle_prepare: code <N>` or `oracle_prepare: timeout <N> s` is among the failures

#### Scenario: No test command
- **WHEN** there is no command, the command is a chain (`&&`, `||`, `;`, `|`: the files would reach only the last link) or `git` fails on the copy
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
